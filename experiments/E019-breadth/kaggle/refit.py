"""Teach the naming step the finds that E017 and E018 left out. The encoders stay as they are, so a processor is enough.

For the development pair every arm is scored at home from what is stored here, one score per name for each development find. For the pair that is shipped only the chosen arm is
learned, and its layer is kept. Nobody from the locked test teaches, with any photograph.
An arm may name which kinds of a job teach, such as {"kinds": {"blair-see": ["photos"]}}, as which world they count, and how much each job is trusted.
"""

import csv
import glob
import json
import os
import subprocess
import time
from collections import Counter

subprocess.run("pip install -q scipy 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402

from skullbench import wide  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
of_run = lambda name, run: next(p for p in find(name) if f"/skull-{run}/" in p)  # noqa: E731
about = {
    r["name"]: r for p in SETTINGS["rows"] for f in find(p) for r in csv.DictReader(open(f))
}
away = json.load(
    open(find("away.json")[0])
)  # finders of the locked test, and those whose finds measure progress


def both(folder, stem=""):
    return unit(
        sum(np.load(f"{folder}/{stem}{w}.npy").astype(np.float32) for w in ("photo", "alone"))
    )


def held(run):
    """Rows and vectors of a finished run, without its pasted pictures. In the shipped run the checked finds teach too."""
    path = of_run("names.json", run)
    rows, x = json.load(open(path))["rows"], both(os.path.dirname(path), "tuned-")
    keep = [i for i, r in enumerate(rows) if r["role"] in ("teach", "check")]
    rows = [
        dict(rows[i], reviewed="1", role="teach" if run.endswith("-final") else rows[i]["role"])
        for i in keep
    ]
    return rows, x[keep]


def more(run, arm):
    """The new finds as the same encoder saw them. While progress is measured, nobody who measures it may teach, since many of these are further pictures of the same skull."""
    not_these = set(away["locked"]) | (set() if run.endswith("-final") else set(away["check"]))
    rows, x = [], []
    for job in SETTINGS["more"]:
        kinds = arm.get("kinds", {}).get(job)
        if kinds == []:
            continue
        folder = os.path.dirname(
            next(p for p in find("names.json") if f"/skull-{job}/all/" in p)
        )
        names = json.load(open(f"{folder}/names.json"))
        some, y = [about[n] for n in names], both(folder, f"{run}-")
        keep = [
            i
            for i, r in enumerate(some)
            if r["who"] not in not_these and (kinds is None or r["kind"] in kinds)
        ]
        world, trust = arm.get("world", {}).get(job), arm.get("trust", 1.0)
        trust = trust.get(job, 1.0) if isinstance(trust, dict) else trust
        rows += [
            dict(some[i], role="teach", reviewed="0", world=world or some[i]["world"],
                 trust=float(some[i]["trust"]) * trust)
            for i in keep
        ]  # fmt: skip
        x.append(y[keep])
    return rows, np.concatenate(x)


def learned(run, arm):
    rows, x = held(run)
    if arm.get("more", 1):
        new, y = more(run, arm)
        known = Counter(r["label"] for r in rows if r["role"] == "teach") + Counter(
            r["label"] for r in new
        )
        keep = [i for i, r in enumerate(new) if known[r["label"]] >= 2]
        rows, x = (
            rows + [new[i] for i in keep],
            np.concatenate([x, y[keep]]),
        )
    some = wide.share(rows, arm.get("most", 200))
    rows, x = [r for r, k in zip(rows, some, strict=True) if k], x[some]
    label, view, world, role = (
        np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role")
    )
    trust, teach = np.array([float(r["trust"] or 0) for r in rows]), role == "teach"
    fitted = wide.fit(
        x[teach],
        label[teach],
        view[teach],
        world[teach],
        trust[teach],
        prior=1.0,
        **arm.get("fit", {}),
    )
    finds = Counter(label[teach & (world == "finds")])
    return rows, x, fitted, finds


for name, arm in SETTINGS["arms"].items():
    for run in SETTINGS["runs"]:
        rows, x, fitted, finds = learned(run, arm)
        teach = sum(r["role"] == "teach" for r in rows)
        say(name, run, teach, "teachers,", len(fitted["keys"]), "classes")
        stem = f"/kaggle/working/{name}-{run}"
        json.dump(dict(finds), open(f"{stem}-finds.json", "w"))
        species, sides = zip(*fitted["keys"], strict=True)
        arrays = dict(
            centre=fitted["style"][0],
            matrix=fitted["style"][1],
            directions=fitted["directions"],
            offsets=fitted["offsets"],
        )
        final = run.endswith("-final")
        np.savez(
            f"{stem}.npz" if final else f"{stem}-layer.npz",
            names=np.array(species),
            sides=np.array(sides),
            blend=16.0,
            **{k: v.cpu().numpy() for k, v in arrays.items()},
        )
        if final:
            continue
        check = np.array([r["role"] == "check" for r in rows])
        s, keys = wide.scores(fitted, x[check]), np.array([k for k, _ in fitted["keys"]])
        listed = np.unique(keys)
        out = np.stack([wide.worlds.added(s[:, keys == k], 16.0) for k in listed], 1)
        truth = np.array([r["label"] for r in rows])[check]
        finds_of = np.array([r["world"] == "finds" for r in rows])[check] & np.isin(
            truth, listed
        )
        say(
            "SAID",
            name,
            run,
            int((listed[out.argmax(1)] == truth)[finds_of].sum()),
            "of",
            int(finds_of.sum()),
            "among",
            len(listed),
            "names",
        )
        np.savez_compressed(f"{stem}.npz", names=listed, scores=out.astype(np.float32))
say("done")
