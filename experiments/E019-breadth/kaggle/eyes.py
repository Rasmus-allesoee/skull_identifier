"""Is there something in the pictures that the pair of E018 does not see? Untrained encoders as a third eye, and a closer look at the teeth.

Every photograph of the development run of E018 is described again, with the same outlines. The naming step is learned from the teachers as before. What each
eye says about the development finds is stored for all names, so that it can be joined with the pair at home. Nothing of the pair is trained.
"""

import csv
import glob
import json
import os
import subprocess
import time

subprocess.run("pip install -q -U timm open_clip_torch 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402

from skullbench import gpu, ground, wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look, levelled, windows  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
of_run = lambda name, run: next(p for p in find(name) if f"/skull-{run}/" in p)  # noqa: E731

held = json.load(open(of_run("names.json", "grey")))
names, rows = held["names"], held["rows"]
if SETTINGS.get("most"):  # a rehearsal
    some = np.random.default_rng(0).permutation(len(names))[: SETTINGS["most"]]
    names, rows = [names[i] for i in some], [rows[i] for i in some]
where = index(nearby("/kaggle/input", "/tmp/photos"))
masks = {
    r["name"]: where[r["file"]]
    for p in find("outline-[0-9]*.csv")
    for r in csv.DictReader(open(p))
    if ground.usable(r) and r["file"] in where
}
say(
    len(names),
    "photographs,",
    sum(n in masks for n in names),
    "outlined,",
    torch.cuda.device_count(),
    "cards",
)
label, view, world, role = (
    np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role")
)
trust = np.array([float(r["trust"] or 0) for r in rows])
teach, check = role == "teach", role == "check"


class Whole(Look):
    def __call__(self, im, alpha=None):
        return super().__call__(im, alpha)[:1]


class Close:
    """Four windows along the skull, in colour or grey."""

    def __init__(self, grey):
        self.grey = grey

    def __call__(self, im, alpha=None):
        return windows(levelled(im, alpha) if self.grey else im, alpha)


def described(name, model, make, size, alone, batch):
    places = [(where[n], masks.get(n) if alone else None) for n in names]
    x = gpu.embed(name, model, places, size, make, batch, say=40).astype(np.float32)
    broken = int((~np.isfinite(x)).any((1, 2)).sum())
    say("vectors", x.shape, "broken", broken)
    if broken > 0.01 * len(x):
        raise ValueError(f"{name} gives broken numbers")
    x = unit(np.nan_to_num(x))
    return x


def scores(tag, x, **how):
    """Learn the naming step from the teachers and store one score per name for every development photograph."""
    fitted = wide.fit(
        x[teach],
        label[teach],
        view[teach],
        world[teach],
        trust[teach],
        **(dict(prior=1.0) | how),
    )
    s = wide.scores(fitted, x[check])
    keys = np.array([k for k, _ in fitted["keys"]])
    listed = np.unique(keys)
    out = np.stack([wide.worlds.added(s[:, keys == k], 16.0) for k in listed], 1)
    finds = (world[check] == "finds") & np.isin(label[check], listed)
    right = (listed[out.argmax(1)] == label[check])[finds]
    np.savez_compressed(
        f"/kaggle/working/said-{tag}.npz", names=listed, scores=out.astype(np.float32)
    )
    say(
        "SAID",
        tag,
        int(right.sum()),
        "of",
        int(finds.sum()),
        "among all",
        len(listed),
        "names",
        how or "",
    )


json.dump(
    dict(names=[n for n, c in zip(names, check, strict=True) if c]),
    open("/kaggle/working/checked.json", "w"),
)


def looked(eye):
    """One vector per photograph from one eye, whole skull and close-ups together."""
    model = gpu.visual(eye["encoder"], eye["size"])
    if eye.get("run"):  # one half of the pair with four windows
        model = tuned(model, of_run("tuned.pt", eye["run"]), 1.0)
        return unit(
            described(
                eye["encoder"], model, Close(eye["grey"]), eye["size"], True, eye["batch"]
            ).sum(1)
        )
    first, names[:] = (
        list(names),
        names[:64],
    )  # a few photographs first, so that a fault costs seconds
    try:
        described(eye["encoder"], model, Look(), eye["size"], False, eye["batch"])
    finally:
        names[:] = first
    x = 0
    for alone in (False, True):
        make = (Whole if eye.get("whole") else Look)(alone=alone)
        y = described(eye["encoder"], model, make, eye["size"], alone, eye["batch"])
        x = x + unit(y[:, 0] + 0.5 * y[:, 1:].sum(1))
    return unit(x)


seen = {}
for eye in SETTINGS["eyes"]:
    if time.time() - start > SETTINGS["stop"]:
        say("no time left for", eye["tag"])
        continue
    try:
        x = looked(eye)
    except (ValueError, RuntimeError) as e:  # the other eyes go on
        say("FAILED", eye["tag"], repr(e)[:300])
        continue
    torch.cuda.empty_cache()
    seen[eye["tag"]] = x
    np.save(f"/kaggle/working/seen-{eye['tag']}.npy", x.astype(np.float16))
    for shrinkage in eye.get("shrinkage", [0.6]):
        scores(f"{eye['tag']}-{shrinkage}", x, shrinkage=shrinkage)

# The same naming step on joined descriptions, which can learn what each eye is good for.
held_at = {n: i for i, n in enumerate(held["names"])}
own = [held_at[n] for n in names]
grey = unit(
    sum(
        np.load(of_run(f"tuned-{w}.npy", "grey")).astype(np.float32) for w in ("photo", "alone")
    )
)[own]
scores("grey", grey)
for tag, x in seen.items():
    for share in SETTINGS["shares"]:
        joined = (
            unit(grey + share * x)
            if x.shape[1] == grey.shape[1]
            else np.concatenate([grey, share * x], 1)
        )
        scores(f"grey+{share}x{tag}", joined)
say("done")
