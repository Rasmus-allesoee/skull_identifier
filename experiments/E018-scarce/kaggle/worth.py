"""Score finished runs on the second ground test, and see what the pasted pictures and the correction are worth in the naming step.

Nothing is trained. Each run describes the pictures of grounds18.py as they are and as a skull alone, with the outline that the models of outline.py
drew on that very picture, and names them with the layer it already has. E017 has only one way of looking. Then the naming layer is learned again from
the stored vectors with and without pasted pictures and correction, and scored on the development finds.
"""

import csv
import glob
import json
import os
import subprocess
import time
from collections import Counter

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402

from skullbench import gpu, ground, wide  # noqa: E402
from skullbench.photos import index  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402
from skullid.species import SPECIES, family  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
size = SETTINGS.get("size", 224)
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
where, listed = index("/kaggle/input"), sorted(SPECIES)
truth = json.load(open(find("truth.json")[0]))
grounds = tuple(f"-{g}." for g in SETTINGS.get("grounds", ("own", "other", "unseen", "grey")))  # a slow machine can take some of them
pictures = sorted(n for n in where if n.startswith("ways2/") and any(g in n for g in grounds))
worth = {
    r["name"]: r
    for p in find("outline-[0-9]*.csv")
    for r in csv.DictReader(open(p))
    if r["name"].startswith("ways2/")
}
masks = {
    n: where[r["file"]] for n, r in worth.items() if ground.usable(r) and r["file"] in where
}
of, kind = zip(
    *(n.split("/")[1].rsplit(".", 1)[0].rsplit("-", 1) for n in pictures), strict=True
)
of, kind, right = np.array(of), np.array(kind), np.array([truth[s] for s in of])
say(len(pictures), "pictures,", len(masks), "with an outline")


def described(visual, alone):
    places = [(where[n], masks.get(n) if alone else None) for n in pictures]
    x = unit(
        gpu.embed("bioclip25", visual, places, size, Look(alone=True), SETTINGS.get("embed", 32), say=100).astype(
            np.float32
        )
    )
    return unit(x[:, 0] + 0.5 * x[:, 1:].sum(1))


def said(fitted, x):
    return np.array(listed)[wide.named(fitted, wide.scores(fitted, x), listed)[0].argmax(1)]


def stored(path):
    with np.load(path) as z:
        z = {k: z[k] for k in z}
    here = {k: wide.tensor(z[k]) for k in ("centre", "matrix", "directions", "offsets")}
    return dict(
        style=(here["centre"], here["matrix"]),
        keys=list(zip(z["names"], z["sides"], strict=True)),
        directions=here["directions"],
        offsets=here["offsets"],
    )


out = []
for run in SETTINGS["runs"]:
    home = next(os.path.dirname(p) for p in find("tuned.pt") if f"/skull-{run}/" in p)
    held = json.load(open(f"{home}/names.json"))
    visual = tuned(gpu.visual("bioclip25", size), f"{home}/tuned.pt", 1.0)
    seen = dict(photo=described(visual, False))
    if isinstance(
        held, list
    ):  # E017 before it saw these finders, with the layer of the first ground test
        table = {r["name"]: r for r in csv.DictReader(open(find("gap.csv")[0]))}
        there = [i for i, n in enumerate(held) if n in table and table[n]["role"] == "teach"]
        rows, x = (
            [table[held[i]] for i in there],
            np.load(f"{home}/tuned-1.0.npy")[there].astype(np.float32),
        )
        layers = dict(
            photo=wide.fit(
                x,
                *(np.array([r[k] for r in rows]) for k in ("label", "view", "world")),
                np.array([float(r["trust"]) for r in rows]),
            )
        )
    else:
        seen["alone"] = described(visual, True)
        seen["both"] = unit(seen["photo"] + seen["alone"])
        layers = {w: stored(f"{home}/model-{w}.npz") for w in seen}
        if SETTINGS.get("plain"):  # the naming step without pasted pictures
            teach = [i for i, r in enumerate(held["rows"]) if r["role"] == "teach"]
            some = {w: np.load(f"{home}/tuned-{w}.npy")[teach].astype(np.float32) for w in ("photo", "alone")}
            some["both"] = unit(some["photo"] + some["alone"])
            about = [np.array([held["rows"][i][k] for i in teach]) for k in ("label", "view", "world")]
            sure = np.array([float(held["rows"][i]["trust"]) for i in teach])
            for w in ("photo", "both"):
                seen[f"{w} plain"] = seen[w]
                layers[f"{w} plain"] = wide.fit(some[w], *about, sure, prior=1.0)
        np.savez(f"/kaggle/working/ways-{run}.npz", photo=seen["photo"], alone=seen["alone"], pictures=pictures)
    for way, x in seen.items():
        guess = said(layers[way], x)
        out += [(run, way, *row) for row in zip(of, kind, right, guess, strict=True)]
        say(
            "GROUND",
            run,
            way,
            {
                k: int((guess == right)[kind == k].sum())
                for k in ("own", "other", "unseen", "grey")
            },
            "of",
            len(truth),
        )
    if isinstance(held, list) or run not in SETTINGS.get("naming", []):
        continue
    rows = held["rows"]
    label, view, world, role = (
        np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role")
    )
    trust = np.array([float(r["trust"]) for r in rows])
    check = (role == "check") & np.isin(label, listed) & (world == "finds")
    x = {w: np.load(f"{home}/tuned-{w}.npy").astype(np.float32) for w in ("photo", "alone")}
    x["both"] = unit(x["photo"] + x["alone"])
    few = np.isin(label[check], SETTINGS["scarce"])
    for way in ("photo", "both"):
        for paste in (0.0, 0.1, 0.3):
            for prior in (0.0, 0.5, 1.0):
                some = (role == "teach") | ((role == "pasted") & (paste > 0))
                fitted = wide.fit(
                    x[way][some],
                    label[some],
                    view[some],
                    world[some],
                    np.where(role == "pasted", paste, trust)[some],
                    prior=prior,
                )
                guess = said(fitted, x[way][check])
                score = wide.tally(
                    label[check], view[check], guess, {k: family(k) for k in SPECIES}
                )
                false = Counter(
                    g
                    for g, t in zip(guess, label[check], strict=True)
                    if g != t and g in SETTINGS["scarce"]
                )
                report = dict(
                    run=run,
                    way=way,
                    pasted=paste,
                    prior=prior,
                    mean=round(score["mean"], 4),
                    right=score["right"],
                )
                report |= dict(
                    scarce=int((guess == label[check])[few].sum()),
                    of=int(few.sum()),
                    wrongly=sum(false.values()),
                )
                say("NAMING", json.dumps(report))
with open("/kaggle/working/grounds.csv", "w") as f:
    csv.writer(f, lineterminator="\n").writerows(
        [("run", "way", "find", "ground", "species", "named"), *out]
    )
say("done on", torch.cuda.get_device_name() if torch.cuda.is_available() else "processors")
