"""Tune an encoder and describe photographs on a TPU, with the photographs, losses and steps of skullbench.tune.

python -m skullbench.chips train SETTINGS.json
python -m skullbench.chips describe WORK.json
One process drives all chips, since Kaggle's machine refuses one process per chip. The batch is the number of photographs
in one step on all chips together. Workers that read photographs start before the chips do, because a process
that already uses them cannot be copied safely. So every training and every description is a run of its own.
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from skullbench import gpu, tune
from skullid.looks import Look


class Chips:
    """All chips as one device. shared() spreads a batch over them."""

    def __init__(self):
        import torch_xla.core.xla_model as xm
        import torch_xla.distributed.spmd as xs
        import torch_xla.runtime as xr

        xr.use_spmd()
        self.many = xr.global_runtime_device_count()
        self.mesh = xs.Mesh(np.arange(self.many), (self.many,), ("data",))
        self.here, self.xm, self.xs = xm.xla_device(), xm, xs

    def shared(self, x):
        x = x.to(self.here)
        self.xs.mark_sharding(x, self.mesh, ("data", *[None] * (x.ndim - 1)))
        return x

    def step(self, wait=False):
        self.xm.mark_step(wait=wait)


def workers(most):
    """How many processes read photographs. What they prepare ahead lies in shared memory, so not too many."""
    return min(max((os.cpu_count() or 2) - 1, 1), most)


def train(settings):
    import torch
    from torch.utils.data import DataLoader

    start, out = time.time(), Path(settings["out"])
    say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
    ready = tune.prepare(settings, say)
    names, seed = ready.names, settings.get("seed", 0)
    data = iter(
        DataLoader(
            tune.drawn(ready, settings, 1 + 100 * seed), settings["batch"], num_workers=workers(96),
            sampler=tune.iter_forever(), persistent_workers=True, prefetch_factor=2,
        )
    )  # fmt: skip
    chips = Chips()
    say(chips.many, "chips,", workers(96), "workers")
    torch.manual_seed(seed)
    model = tune.build(settings, [len(n) for n in names])
    if settings.get("begin"):
        tune.begun(model, settings["begin"], names)
    model = model.to(chips.here)
    if settings.get("checkpointing"):
        model.visual.set_grad_checkpointing(True)
    parts = tune.groups(
        model, settings["blocks"], settings["rate"], settings["decay"], settings["heads"]
    )
    best = torch.optim.AdamW(parts, betas=(0.9, 0.98), foreach=False)
    prior = ready.shares and [
        torch.tensor(s, dtype=torch.float32, device=chips.here) for s in ready.shares
    ]
    steps, warm, history = settings["steps"], max(settings["steps"] // 20, 1), []
    seen, since, late = [], time.time(), False
    model.train()
    for step in range(steps):
        x, y = next(data)
        x, y = chips.shared(x), chips.shared(y)
        for g in best.param_groups:
            g["lr"] = g["top"] * tune.pace(step, steps, warm)
        with torch.autocast("xla", dtype=torch.bfloat16):
            found = model(gpu.scaled(x, settings["encoder"], chips.here))
        losses = [
            w * tune.named_loss(f.float(), y[:, i], y[:, -1], prior[i] if prior else None)
            for i, (f, w) in enumerate(zip(found, settings["weights"], strict=True))
        ]
        sum(losses).backward()
        torch.nn.utils.clip_grad_norm_([p for g in best.param_groups for p in g["params"]], 1.0)
        best.step()
        best.zero_grad(set_to_none=True)
        seen.append(
            torch.stack([losses[0].detach(), (found[0].argmax(1) == y[:, 0]).float().mean()])
        )
        chips.step()
        done = step + 1
        if done % settings["say"] == 0 or done == steps or done == 3:
            loss, right = torch.stack(seen).mean(0).tolist()
            speed = len(seen) * settings["batch"] / (time.time() - since)
            history.append(dict(step=done, loss=loss, right=right, speed=speed))
            say(
                done,
                "of",
                steps,
                "loss",
                round(loss, 3),
                "right",
                round(right, 3),
                "images/s",
                round(speed),
            )
            seen, since = [], time.time()
            if not np.isfinite(loss):
                raise SystemExit("The loss is no number")
            late = time.time() - start > settings["seconds"]
        if late:
            say("out of time")
            break
    kept = {
        k: p.detach().cpu().half()
        for k, p in model.visual.named_parameters()
        if p.requires_grad
    }
    torch.save(kept, out / "tuned.pt")
    heads = [h.detach().cpu().half() for h in model.heads]
    torch.save(dict(names=names, heads=heads), out / "heads.pt")
    (out / "history.json").write_text(
        json.dumps(dict(settings=settings, history=history), indent=1)
    )
    say("finished", len(kept), "tensors")
    os._exit(0)  # the workers never end by themselves


def describe(work):
    """Vectors of every look at every photograph, in full precision, one file for each list of places."""
    import torch
    from torch.utils.data import DataLoader

    start = time.time()
    say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
    batch, size, lists = work["batch"], work["size"], []
    for w in work["lists"]:
        places = [(tuple(p), m and tuple(m)) for p, m in w["places"]]
        data = DataLoader(
            gpu.Pictures(places, size, Look(w["alone"], work.get("grey", False))), batch, num_workers=workers(24), prefetch_factor=2
        )  # fmt: skip
        lists.append((w["file"], len(places), iter(data)))
    chips = Chips()
    visual = tune.tuned(gpu.visual(work["encoder"], size), work["tuned"], 1.0)
    visual = visual.to(chips.here).eval()
    say(chips.many, "chips")
    for file, many, data in lists:
        found = []
        for x in data:
            n, looks = x.shape[:2]
            if n < batch:  # every step has the same shape, or the chips prepare anew
                x = torch.cat([x, x[:1].expand(batch - n, *x.shape[1:])])
            with torch.no_grad():
                z = visual(
                    gpu.scaled(chips.shared(x.flatten(0, 1)), work["encoder"], chips.here)
                )
            chips.step()
            found.append(
                z.float().cpu().numpy().reshape(batch, looks, -1)[:n].astype(np.float16)
            )
        found = np.concatenate(found)
        assert len(found) == many
        np.save(file, found)
        say("described", many, "for", Path(file).name)
    os._exit(0)


if __name__ == "__main__":
    dict(train=train, describe=describe)[sys.argv[1]](json.loads(Path(sys.argv[2]).read_text()))
