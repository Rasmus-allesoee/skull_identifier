"""Tune an encoder and describe photographs on a TPU, with the photographs, losses and steps of skullbench.tune.

python -m skullbench.chips train SETTINGS.json
python -m skullbench.chips describe WORK.json
One process drives all chips, since Kaggle's machine refuses one process per chip. The batch is the number of photographs
in one step on all chips together. Workers that read photographs start before the chips do, because a process
that already uses them cannot be copied safely. So every training and every description is a run of its own.

The chips compile every new kind of step for minutes. Two things keep the kinds few. All batches have the same shape, and the learning
rate goes in as a number on the chips. Equal plain numbers are sent once, so the step itself changed whenever two blocks happened to round to the
same rate, 20 times in 60 steps of a test.
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from skullbench import gpu, tune
from skullid.looks import Look

LAST = "the chips are done"  # the last line of every run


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

    def number(self, value):
        """A number that lives on the chips and is never taken for an equal one in the step, such as a loss weight of 0.5.

        Single numbers are, even as tensors, so it travels in a list.
        """
        import torch

        return torch.tensor([value], dtype=torch.float32).to(self.here)[0]

    def step(self, wait=False):
        self.xm.mark_step(wait=wait)

    def compiled(self):
        """How many kinds of steps were compiled so far, and the seconds that took."""
        import torch_xla.debug.metrics as met

        found = met.metric_data("CompileTime")
        return (found[0], round(found[1] / 1e9)) if found else (0, 0)


def workers(most):
    """How many processes read photographs. What they prepare ahead lies in shared memory, so not too many."""
    return min(max((os.cpu_count() or 2) - 1, 1), most)


def leave(*opened):
    """End this process and the workers of its loaders, and say so.

    The first long run on a TPU said that it had finished, and then whoever had started it waited for the end of its output until the machine
    was taken away. A worker that outlives us holds that output open, so none may, and the last line tells the other side to stop reading.
    """
    for data in opened:
        for worker in getattr(data, "_workers", []):
            worker.kill()
    print(LAST, flush=True)
    os._exit(0)


def filled(x, size):
    """A last batch with fewer pictures gets copies of its first one, since a new shape would be compiled anew."""
    import torch

    x = torch.as_tensor(x)
    return torch.cat([x, x[:1].expand(size - len(x), *x.shape[1:])]) if len(x) < size else x


def train(settings):
    import torch
    from torch.utils.data import DataLoader

    start = time.time()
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
    best = torch.optim.AdamW(parts, betas=(0.9, 0.98), foreach=False, capturable=True)
    prior = ready.shares and [
        torch.tensor(s, dtype=torch.float32, device=chips.here) for s in ready.shares
    ]
    half = lambda: torch.autocast("xla", dtype=torch.bfloat16)  # noqa: E731

    def batches(places):
        look = gpu.grey if settings.get("grey") == 1 else gpu.whole
        return gpu.threaded(gpu.Pictures(places, settings["size"], look), 64, threads=32)

    def named(x):
        with torch.no_grad(), half():
            some = chips.shared(filled(x[:, 0], 64))
            found = model(gpu.scaled(some, settings["encoder"], chips.here))[0]
        chips.step()
        return found.float().cpu().numpy()[: len(x)]

    steps, warm, history = settings["steps"], max(settings["steps"] // 20, 1), []
    seen, since, waited, late = [], time.time(), 0.0, False
    model.train()
    for step in range(steps):
        asked = time.time()
        x, y = next(data)
        waited += time.time() - asked
        x, y = chips.shared(x), chips.shared(y)
        slow = chips.number(tune.pace(step, steps, warm))
        for g in best.param_groups:
            g["lr"] = g["top"] * slow
        with half():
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
            loss, right = np.mean([v.cpu().numpy() for v in seen], 0)
            speed = len(seen) * settings["batch"] / (time.time() - since)
            say(
                done, "of", steps, "loss", round(float(loss), 3), "right", round(float(right), 3), "images/s", round(speed),
                "waited", round(waited), "s for pictures, compiled", *chips.compiled(),
            )  # fmt: skip
            seen, since, waited = [], time.time(), 0.0
            if not np.isfinite(loss):
                raise SystemExit("The loss is no number")
            late = time.time() - start > settings["seconds"]
        if done % settings["check"] == 0 or done == steps or late:
            model.eval()
            told, kept = tune.measured(ready, settings, batches, named)
            model.train()
            history.append(dict(step=done, **told))
            say("CHECK", json.dumps({k: round(float(v), 4) for k, v in history[-1].items()}))
            many = tune.saved(model, names, settings, history, kept)
            since = time.time()
        if late:
            say("out of time")
            break
    say("finished", many, "tensors")
    leave(data)


def describe(work):
    """Vectors of every look at every photograph, in full precision, one file for each list of places."""
    import torch
    from torch.utils.data import DataLoader

    start = time.time()
    say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
    batch, size, lists = work["batch"], work["size"], []
    each = workers(96) // len(work["lists"]) or 1
    for w in work["lists"]:
        places = [(tuple(p), m and tuple(m)) for p, m in w["places"]]
        look = Look(w["alone"], w.get("grey", work.get("grey", False)))
        data = DataLoader(
            gpu.Pictures(places, size, look), batch, num_workers=each, prefetch_factor=2
        )
        lists.append((w["file"], len(places), iter(data)))
    chips = Chips()
    visual = tune.tuned(gpu.visual(work["encoder"], size), work["tuned"], 1.0)
    visual = visual.to(chips.here).eval()
    say(chips.many, "chips")
    for file, many, data in lists:
        found = []
        for n, x in enumerate(data):
            looks = x.shape[1]
            with torch.no_grad():
                some = chips.shared(filled(x, batch).flatten(0, 1))
                z = visual(gpu.scaled(some, work["encoder"], chips.here))
            chips.step()
            z = z.float().cpu().numpy().reshape(batch, looks, -1)[: len(x)]
            found.append(z.astype(np.float16))
            if n % work.get("say", 100) == 0:
                say(sum(map(len, found)), "of", many, "compiled", *chips.compiled())
        found = np.concatenate(found)
        assert len(found) == many
        np.save(file, found)
        say("described", many, "for", Path(file).name)
    leave(*[data for *_, data in lists])


if __name__ == "__main__":
    dict(train=train, describe=describe)[sys.argv[1]](json.loads(Path(sys.argv[2]).read_text()))
