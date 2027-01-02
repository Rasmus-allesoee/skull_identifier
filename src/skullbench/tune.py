"""Tune the last blocks of an encoder on named skulls, on all cards of one machine.

torchrun --nproc_per_node=N -m skullbench.tune SETTINGS.json
The table named in the settings has one row per photograph with name, label, genus, family, view, world, trust and
role. Rows with the role teach are learned from, rows with the role check only measure progress. Three heads
name species, genus and family on the same normalised vector that the identifier uses, so what is learned
sits in the encoder and the heads can be thrown away.
"""

import contextlib
import csv
import io
import json
import math
import os
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

from skullbench import gpu, ground, wide
from skullbench.photos import index, read
from skullid.crop import closeups
from skullid.species import SPECIES

RANKS = ("label", "genus", "family")


def changed(im, size, rng, much=0.4):
    """One view of a skull as another person might have photographed it."""
    way = rng.random()
    if way < 0.35:
        im = closeups(im)[rng.integers(2)]
    elif way < 0.65:
        share = np.sqrt(rng.uniform(0.35, 1.0))
        w, h = (max(int(v * share), 16) for v in im.size)
        x, y = (int(rng.integers(0, a - b + 1)) for a, b in zip(im.size, (w, h), strict=True))
        im = im.crop((x, y, x + w, y + h))
    im = im.copy()
    im.thumbnail((int(size * 1.2),) * 2, Image.Resampling.BICUBIC)
    if rng.random() < 0.5:
        im = ImageOps.mirror(im)
    turn = 90 * int(rng.integers(4)) if rng.random() < 0.4 else 0
    if rng.random() < 0.5:
        turn += rng.uniform(-20, 20)
    if turn:
        im = im.rotate(turn, Image.Resampling.BILINEAR, expand=True)
    for change in (ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color):
        im = change(im).enhance(rng.uniform(1 - much, 1 + much))
    if rng.random() < 0.15:
        im = ImageOps.grayscale(im).convert("RGB")
    if rng.random() < 0.25:
        small = max(int(max(im.size) * rng.uniform(0.3, 0.8)), 32)
        big = im.size
        im.thumbnail((small, small), Image.Resampling.BILINEAR)
        im = im.resize(big, Image.Resampling.BILINEAR)
    return gpu.square(im, size)


def kind(row):
    """Finds, museum photographs, pictures of 3D scans and pasted ones differ in look, and each kind lacks some species."""
    if row["name"].split("/")[0] in ("pasted", "moved"):
        return "pasted"
    return row["world"] if row["world"] in ("finds", "scans") else "museum"


def chances(rows, power, finds, listed, overall=None, enough=None):
    """How often each photograph is drawn. Common species count more, but less than their number.

    finds is the share of finds where a species has museum photographs too, or a share for each of finds, museum and scans.
    overall holds how much of everything each of them gets. Without it a thousand names from museums would push the finds aside.
    enough is the number of photographs after which a species outside the northern list is not drawn more often for having more. Seven thousand raccoons then show
    more raccoons, but not more often.
    """
    parts = finds if isinstance(finds, dict) else dict(finds=finds, museum=1 - finds)
    labels = np.array([r["label"] for r in rows])
    places = np.array(
        [r["world"] if r["world"] in ("finds", "scans") else "museum" for r in rows]
    )
    trust = np.array([float(r["trust"]) for r in rows])
    out = np.zeros(len(rows))
    for k in np.unique(labels):
        mine = labels == k
        here = np.unique(places[mine])
        whole = sum(parts[p] for p in here)
        for p in here:
            m = mine & (places == p)
            out[m] = parts[p] / whole * trust[m] / trust[m].sum()
        much = min(trust[mine].sum(), enough if enough and k not in SPECIES else np.inf)
        out[mine] *= much**power * (listed if k in SPECIES else 1)
    for p, share in (overall or {}).items():
        out[places == p] *= share / max(out[places == p].sum(), 1e-12)
    return out / out.sum()


def shares(targets, kinds, chance, size):
    """(kind of every photograph, how often each class is drawn within its kind), from the chances of being drawn.

    A find of a mink then competes only with species that have finds. Without this the encoder learns that whatever looks
    like a find cannot be a stoat, because hardly any stoat was found by the people who photograph mink.
    """
    names, at = np.unique(kinds, return_inverse=True)
    mass = np.zeros((len(names), size))
    np.add.at(mass, (at, targets), chance)
    return at, mass / mass.sum(1, keepdims=True)


def pooled(targets, looks, chance, size, moved):
    """shares() when skulls laid on a new ground are a kind of their own, whoever photographed them.

    moved is how often each photograph is laid on a new ground. There a museum polecat competes with the mink of a finder, which
    it never does while the two count as different kinds. The new kind is the last row.
    """
    at, own = shares(targets, looks, chance * (1 - moved), size)
    mass = np.bincount(targets, chance * moved, minlength=size)
    return at, np.vstack([own, mass / mass.sum()])


def named_loss(found, target, kinds, share, smooth=0.1):
    """Cross entropy, among the classes that a kind of photograph really has when share is given."""
    import torch
    from torch.nn.functional import cross_entropy, log_softmax

    if share is None:
        return cross_entropy(found, target, label_smoothing=smooth)
    known = share[kinds]
    aim = smooth * known
    aim[torch.arange(len(target), device=target.device), target] += 1 - smooth
    return -(aim * log_softmax(found + known.clamp_min(1e-13).log(), 1)).sum(1).mean()


class Grounds:
    """Outlines of skulls and empty grounds of finds, and how often a skull keeps its own ground.

    mix gives the shares of its own, an even and another finder's ground, for finds and for museum skulls. Skulls without a
    believed outline keep their own ground. grey takes the colour out of every picture and gives all skulls the same tones. As a number
    it is how often that happens, so that one encoder learns to read both.
    """

    def __init__(self, folder, where, mix, broken=0.0, grey=False):
        self.broken, self.grey = broken, grey
        outlines, empty = (
            [r for r in csv.DictReader(open(Path(folder) / n)) if r["file"] in where]
            for n in ("outlines.csv", "grounds.csv")
        )
        self.mix = {k: np.cumsum(v) / np.sum(v) for k, v in mix.items()}
        self.alpha = {r["name"]: where[r["file"]] for r in outlines if ground.believed(r)}
        self.empty = [
            (where[r["file"]], [float(r[k]) for k in ("red", "green", "blue", "spread")])
            for r in empty
        ]

    def moved(self, row):
        """How often this photograph is laid on a new ground."""
        mine = "finds" if row["world"] == "finds" else "museum"
        return 1 - self.mix[mine][0] if row["name"] in self.alpha else 0.0

    def view(self, im, row, size, rng):
        """The skull on a ground drawn for it or on its own, and whether the ground is new."""
        grey = self.grey if self.grey in (0, 1) else rng.random() < self.grey
        mine = "finds" if row["world"] == "finds" else "museum"
        way = ground.WAYS[int(np.searchsorted(self.mix[mine], rng.random(), side="right"))]
        alpha = None
        if row["name"] in self.alpha and (way != "own" or grey):
            alpha = Image.open(io.BytesIO(read(self.alpha[row["name"]]))).convert("L")
        much = 0.4
        if grey:  # the tones are set anew before every answer, so they vary less
            im, much = ground.reshot(im, alpha, rng), 0.25
        if way == "own" or alpha is None:
            return changed(im, size, rng, much), False
        other = wanted = None
        if way == "other":
            place, wanted = self.empty[rng.integers(len(self.empty))]
            other = Image.open(io.BytesIO(read(place))).convert("RGB")
            if grey:
                other, wanted = (
                    ground.greyed(other),
                    [float(np.mean(wanted[:3]))] * 3 + wanted[3:],
                )
        # A museum skull takes on more of the colour of what finders photograph.
        pull = (0.0, 0.6) if mine == "finds" else (0.3, 1.0)
        out = ground.swapped(im, alpha, rng, size, other, wanted, pull, self.broken)
        out = ground.greyed(out) if grey else out
        return gpu.square(ground.weathered(out, rng, much), size), True


class Draws:
    """Endless teaching photographs. Every worker and card has its own order."""

    def __init__(self, rows, places, chance, targets, size, seed, grounds=None, laid=None):
        self.laid = laid  # the kind of a skull on a new ground, when that is a kind of its own
        self.rows, self.places, self.chance = rows, places, chance
        self.targets, self.size, self.seed, self.grounds = targets, size, seed, grounds

    def __len__(self):
        return 10**9

    def __getitem__(self, i):
        rng = np.random.default_rng([self.seed, i])
        while True:
            j = int(np.searchsorted(self.chance, rng.random()))
            j = min(j, len(self.rows) - 1)
            try:
                with Image.open(io.BytesIO(read(self.places[j]))) as im:
                    im, moved = im.convert("RGB"), False
                    if self.grounds:
                        out, moved = self.grounds.view(im, self.rows[j], self.size, rng)
                    else:
                        out = changed(im, self.size, rng)
                about = self.targets[j]
                if self.laid is not None and moved:
                    about = np.append(about[:-1], self.laid)
                return out, about
            except OSError:
                continue


def parts_of(visual):
    """The blocks of an encoder and the weights that come after them, for open_clip and for timm."""
    if hasattr(visual, "inner"):
        return list(visual.inner.blocks), list(visual.inner.norm.parameters())
    end = [*visual.ln_post.parameters(), *([visual.proj] if visual.proj is not None else [])]
    return list(visual.transformer.resblocks), end


def groups(model, last, rate, decay, heads):
    """Later blocks learn faster than earlier ones. Everything before the first tuned block is still."""
    v = model.visual
    blocks, end = parts_of(v)
    for p in v.parameters():
        p.requires_grad = False
    found = []
    for i, b in enumerate(blocks[len(blocks) - last :]):
        found.append((list(b.parameters()), rate * decay ** (last - 1 - i)))
    found += [(end, rate), (list(model.heads.parameters()), heads)]
    out = []
    for some, r in found:
        for p in some:
            p.requires_grad = True
        out.append(dict(params=[p for p in some if p.ndim > 1], lr=r, top=r, weight_decay=0.05))
        out.append(dict(params=[p for p in some if p.ndim < 2], lr=r, top=r, weight_decay=0.0))
    return [g for g in out if g["params"]]


def build(settings, sizes):
    import torch

    class Named(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.visual = gpu.visual(settings["encoder"], settings["size"])
            width = self.visual.output_dim
            self.heads = torch.nn.ParameterList(
                [torch.nn.Parameter(torch.randn(n, width) * 0.02) for n in sizes]
            )

        def forward(self, x):
            z = torch.nn.functional.normalize(self.visual(x), dim=-1)
            unit = torch.nn.functional.normalize
            return [settings["scale"] * z @ unit(h, dim=-1).T for h in self.heads]

    return Named()


def tuned(visual, path, amount=1.0):
    """Move an encoder towards the tuned weights. Halfway is often steadier on new photographs."""
    import torch

    state = torch.load(path, map_location="cpu", weights_only=True)
    now = dict(visual.named_parameters())
    with torch.no_grad():
        for k, v in state.items():
            now[k].lerp_(v.to(now[k]), amount)
    return visual


def averaged(paths):
    """The mean of the weights of several trainings that began from the same encoder. It can be as good as asking all of them, at the price of one."""
    import torch

    states = [torch.load(p, map_location="cpu", weights_only=True) for p in paths]
    if any(set(s) != set(states[0]) for s in states):
        raise ValueError("These trainings changed different blocks")
    return {k: sum(s[k].float() for s in states) / len(states) for k in states[0]}


def begun(model, folder, names):
    """Go on from an earlier run, at any picture size. Classes are matched by name, so some may be new."""
    import torch

    tuned(model.visual, Path(folder) / "tuned.pt")
    held = torch.load(Path(folder) / "heads.pt", map_location="cpu", weights_only=True)
    with torch.no_grad():
        for head, new, old, found in zip(
            model.heads, names, held["names"], held["heads"], strict=True
        ):
            at = {n: i for i, n in enumerate(old)}
            for i, n in enumerate(new):
                if n in at:
                    head[i] = found[at[n]].to(head)
    return model


def prepare(settings, say=print):
    """What a training needs apart from a machine, the photographs, how often each is drawn and what it competes with."""
    rows = [r for r in csv.DictReader(open(settings["table"]))]
    where = index(settings["images"])
    rows = [r for r in rows if r["name"] in where]
    teach = [r for r in rows if r["role"] == "teach"]
    check = [r for r in rows if r["role"] == "check" and r["label"] in SPECIES]
    others = [r for r in rows if r["role"] == "check" and r["label"] not in SPECIES]
    names = [sorted({r[k] for r in teach}) for k in RANKS]
    codes = [{n: i for i, n in enumerate(some)} for some in names]
    targets = np.array([[c[r[k]] for k, c in zip(RANKS, codes, strict=True)] for r in teach])
    say(len(teach), "teach", len(check), "check", "classes", [len(n) for n in names])
    chance = chances(
        teach,
        settings["power"],
        settings["finds"],
        settings["listed"],
        settings.get("overall"),
        settings.get("enough"),
    )
    looks = [kind(r) for r in teach]
    grounds = laid = found = None
    if settings.get("mix"):
        grounds = Grounds(
            settings["outlines"],
            where,
            settings["mix"],
            settings.get("broken", 0.0),
            settings.get("grey", False),
        )
        say(len(grounds.alpha), "outlines", len(grounds.empty), "empty grounds")
    if settings.get("prior"):
        if settings.get("shared"):
            laid, moved = len(set(looks)), np.array([grounds.moved(r) for r in teach])
            found = [
                pooled(targets[:, i], looks, chance, len(n), moved)[1]
                for i, n in enumerate(names)
            ]
            say("on a new ground", round(float((chance * moved).sum()), 3))
        else:
            found = [
                shares(targets[:, i], looks, chance, len(n))[1] for i, n in enumerate(names)
            ]
        kinds = [*np.unique(looks), "laid"]
        say("kinds", {k: int((s > 0).sum()) for k, s in zip(kinds, found[0], strict=False)})
    targets = np.column_stack([targets, np.unique(looks, return_inverse=True)[1]])
    return SimpleNamespace(
        rows=rows, where=where, teach=teach, check=check, others=others, names=names, targets=targets,
        chance=np.cumsum(chance), shares=found, laid=laid, grounds=grounds,
    )  # fmt: skip


def drawn(ready, settings, seed):
    """Endless teaching photographs from what prepare() found."""
    places = [ready.where[r["name"]] for r in ready.teach]
    return Draws(
        ready.teach, places, ready.chance, ready.targets, settings["size"], seed, ready.grounds, ready.laid
    )  # fmt: skip


def charge(said):
    """Percent left in the battery, from what `pmset -g batt` says. None for a computer without one."""
    found = re.search(r"(\d+)%", said)
    return int(found[1]) if found else None


def rest(say, least=30, enough=60, ask=None, wait=time.sleep):
    """Pause while a laptop runs low. A weak charger gives less than training takes, and an empty battery would lose the run."""
    import subprocess

    ask = ask or (
        lambda: charge(
            subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
        )
    )
    left = ask()
    if left is None or left >= least:
        return
    say("resting, the battery is at", left, "percent")
    while (ask() or 100) < enough:
        wait(120)
    say("going on")


def pace(step, steps, warm):
    """Share of the top learning rate. Rises over the first steps, then falls like half a cosine."""
    return min((step + 1) / warm, 1) * 0.5 * (1 + math.cos(math.pi * min(step / steps, 1)))


def measured(ready, settings, batches, named):
    """Names the check photographs by the species head alone, on whole crops. Quicker and lower than the full recipe.

    batches() opens stacks of pictures for a list of places and named() gives what the head says to a stack. With broad all
    check photographs are also counted among all names, and every guess comes back too, so that two runs can be compared find by find.
    """
    names, check, broad = ready.names[0], ready.check, settings.get("broad")
    listed = [i for i, n in enumerate(names) if n in SPECIES]
    some, guess, free = check + (ready.others if broad else []), [], []
    for x in batches([ready.where[r["name"]] for r in some]):
        found = named(x)
        guess += [names[listed[i]] for i in found[:, listed].argmax(1)]
        free += [names[i] for i in found.argmax(1)]
    families = {r["label"]: r["family"] for r in ready.rows}
    told = wide.tally(
        [r["label"] for r in check], [r["view"] for r in check], guess[: len(check)], families
    )
    kept = [[r["name"], r["label"], g, f] for r, g, f in zip(some, guess, free, strict=True)]
    if broad:
        told["every"] = sum(label == f for _, label, _, f in kept)
    return told, kept if broad else []


def saved(model, names, settings, history, kept=()):
    """Write the tuned weights, the heads, the scores so far and the guesses of the last check."""
    import torch

    out = Path(settings["out"])
    still = {
        k: p.detach().cpu().half()
        for k, p in model.visual.named_parameters()
        if p.requires_grad
    }
    torch.save(still, out / "tuned.pt")
    heads = [h.detach().cpu().half() for h in model.heads]
    torch.save(dict(names=names, heads=heads), out / "heads.pt")
    (out / "history.json").write_text(
        json.dumps(dict(settings=settings, history=history), indent=1)
    )
    if kept:
        (out / "guesses.json").write_text(json.dumps(kept))
    return len(still)


def main(settings):
    import torch
    import torch.distributed as dist
    from torch.utils.data import DataLoader

    rank, cards = int(os.environ["LOCAL_RANK"]), int(os.environ["WORLD_SIZE"])
    fast = torch.cuda.is_available()
    # An Apple chip trains alone, at about half the speed of two T4. A processor is only good for a rehearsal with a toy.
    apple = not fast and torch.backends.mps.is_available() and settings["encoder"] != "toy"
    if fast:
        torch.cuda.set_device(rank)
    here = torch.device("cuda", rank) if fast else torch.device("mps" if apple else "cpu")
    half = lambda: torch.autocast(  # noqa: E731
        here.type, torch.float16 if fast else torch.bfloat16, fast or apple
    )
    if not apple:
        dist.init_process_group("nccl" if fast else "gloo")
    start = time.time()
    say = lambda *a: rank == 0 and print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731

    ready = prepare(settings, say)
    names = ready.names
    torch.manual_seed(settings.get("seed", 0))
    model = build(settings, [len(n) for n in names])
    if settings.get("begin"):
        begun(model, settings["begin"], names)
    model = model.to(here)
    if settings.get("checkpointing"):
        model.visual.set_grad_checkpointing(True)
    parts = groups(
        model, settings["blocks"], settings["rate"], settings["decay"], settings["heads"]
    )
    best = torch.optim.AdamW(parts, betas=(0.9, 0.98))
    many = model
    if not apple:
        many = torch.nn.parallel.DistributedDataParallel(
            model, device_ids=[rank] if fast else None, gradient_as_bucket_view=True
        )
    scaler = torch.cuda.amp.GradScaler(init_scale=2.0**12, enabled=fast)
    prior = ready.shares and [
        torch.tensor(s, dtype=torch.float32, device=here) for s in ready.shares
    ]
    draws = drawn(ready, settings, rank + 1 + 100 * settings.get("seed", 0))
    data = DataLoader(
        draws, settings["batch"], num_workers=6 if apple else max((os.cpu_count() or 2) // cards, 1), pin_memory=fast,
        sampler=iter_forever(), persistent_workers=True, prefetch_factor=4,
    )  # fmt: skip
    steps, warm = settings["steps"], max(settings["steps"] // 20, 1)
    seen, history = [0.0, 0.0], []

    def batches(places):
        look = gpu.grey if settings.get("grey") == 1 else gpu.whole
        return DataLoader(gpu.Pictures(places, settings["size"], look), 64, num_workers=2)

    def named(x):
        with torch.inference_mode(), half():
            return (
                model(gpu.scaled(x[:, 0], settings["encoder"], here))[0].float().cpu().numpy()
            )

    model.train()
    for step, (x, y) in enumerate(data):
        if apple and step % 25 == 0:
            rest(say)
        slow = pace(step, steps, warm)
        for g in best.param_groups:
            g["lr"] = g["top"] * slow
        y, pieces = y.to(here, non_blocking=True), settings.get("pieces", 1)
        # A batch too large for the memory goes through in equal pieces. The step stays the same, since their losses are averaged.
        for n, (few, aim) in enumerate(zip(x.chunk(pieces), y.chunk(pieces), strict=True), 1):
            more = not apple and n < pieces
            with many.no_sync() if more else contextlib.nullcontext():
                with half():
                    found = many(gpu.scaled(few, settings["encoder"], here))
                losses = [
                    w
                    * named_loss(f.float(), aim[:, i], aim[:, -1], prior[i] if prior else None)
                    for i, (f, w) in enumerate(zip(found, settings["weights"], strict=True))
                ]
                scaler.scale(sum(losses) / pieces).backward()
            seen[0] += float(losses[0].detach()) / pieces
            seen[1] += float((found[0].argmax(1) == aim[:, 0]).float().mean()) / pieces
        scaler.unscale_(best)
        torch.nn.utils.clip_grad_norm_([p for g in best.param_groups for p in g["params"]], 1.0)
        scaler.step(best)
        scaler.update()
        best.zero_grad(set_to_none=True)
        done = step + 1
        if done % settings["say"] == 0:
            speed = done * settings["batch"] * cards / (time.time() - start)
            say(done, "of", steps, "loss", round(seen[0] / settings["say"], 3), "right",
                round(seen[1] / settings["say"], 3), "images/s", round(speed))  # fmt: skip
            seen = [0.0, 0.0]
        late = torch.tensor(float(time.time() - start > settings["seconds"]), device=here)
        if not apple:
            dist.broadcast(late, 0)
        if done % settings["check"] == 0 or done == steps or late:
            if rank == 0:
                model.eval()
                told, kept = measured(ready, settings, batches, named)
                model.train()
                history.append(dict(step=done, **told))
                say("CHECK", json.dumps({k: round(v, 4) for k, v in history[-1].items()}))
                saved(model, names, settings, history, kept)
            if not apple:
                dist.barrier()
            if done == steps or late:
                break
    say("finished", round(torch.cuda.max_memory_allocated() / 1e9, 1) if fast else 0, "GB")
    if not apple:
        dist.destroy_process_group()


def iter_forever():
    class Order:
        def __iter__(self):
            return iter(range(10**9))

        def __len__(self):
            return 10**9

    return Order()


if __name__ == "__main__":
    main(json.loads(Path(sys.argv[1]).read_text()))
