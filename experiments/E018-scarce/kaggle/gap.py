"""What finds of a species lose when only its museum skulls teach, and what brings it back without tuning.

Works on vectors that earlier runs left behind. Every arm is one fit of the recipe with other teachers.
"""

import csv
import glob
import json
import os
import subprocess
import time

import numpy as np

if json.loads(os.environ["JOB"]).get("pasted"):
    subprocess.run("pip install -q open_clip_torch", shell=True, check=True)

from skullbench import gpu, wide
from skullbench.photos import index, nearby
from skullbench.tune import tuned
from skullid.species import SPECIES

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
NAMES = sorted(SPECIES)
table = {r["name"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/gap.csv", recursive=True)[0]))}


def load(folder, stem):
    place = os.path.dirname(glob.glob(f"/kaggle/input/**/{folder}/**/{stem}.npy", recursive=True)[0])
    rows, parts = [], []
    for names, vectors in (("names", stem), ("later", stem + "-later")):
        some = json.load(open(f"{place}/{names}.json"))
        there = [i for i, n in enumerate(some) if n in table]
        rows += [table[some[i]] for i in there]
        parts.append(np.load(f"{place}/{vectors}.npy")[there].astype(np.float32))
    x = np.concatenate(parts)
    return rows, x / np.linalg.norm(x, axis=1, keepdims=True)


def described(name, places):
    """Whole crop and two close-ups, weighted as in the identifier."""
    visual = gpu.visual(name)
    if SETTINGS.get("weights"):  # the encoder of a tuned run instead of the one it started from
        path = [p for p in glob.glob("/kaggle/input/**/tuned.pt", recursive=True) if f"/{SETTINGS['weights']}/" in p][0]
        visual = tuned(visual, path, 1.0)
    x = gpu.embed(name, visual, places, 224, gpu.three, 32, say=50).astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)


def pictures(encoder):
    """Pasted pictures that earlier jobs made, as rows with their vectors."""
    rows = [r for f in glob.glob("/kaggle/input/**/pasted-*.csv", recursive=True) for r in csv.DictReader(open(f))]
    if not rows:
        return [], None
    where = index(nearby("/kaggle/input", "/tmp/photos"))
    rows = [r for r in rows if r["name"] in where]
    x = described(encoder, [where[r["name"]] for r in rows])
    np.save(f"/kaggle/working/pasted-{encoder}.npy", x.astype(np.float16))
    json.dump([r["name"] for r in rows], open("/kaggle/working/pasted-names.json", "w"))
    return rows, x


def transplanted(x, label, view, world, use, only, most, rng):
    """Museum skulls of some species moved to where finds lie, by what separates the two in other species.

    Each copy adds the gap between one real find and the museum average of that find's own species and side.
    """
    museum = world != "finds"
    gaps = {}
    for v in np.unique(view):
        out = []
        for k in np.unique(label[use]):
            mine = use & (label == k) & (view == v)
            if k not in only and (mine & museum).sum() >= 3 and (mine & ~museum).sum() >= 3:
                f = np.flatnonzero(mine & ~museum)[:30]
                out.append(x[f] - x[mine & museum].mean(0))
        gaps[v] = out
    extra, names, sides = [], [], []
    for k in only:
        for v in np.unique(view):
            mine = np.flatnonzero(use & (label == k) & (view == v) & museum)
            if not len(mine) or not gaps[v]:
                continue
            for i in rng.choice(mine, most):
                some = gaps[v][rng.integers(len(gaps[v]))]
                extra.append(x[i] + some[rng.integers(len(some))])
                names.append(k)
                sides.append(v)
    return np.array(extra, np.float32), names, sides


def projected(x, label, view, world, use, many):
    """The directions that separate museum from finds, over species that have both, taken out of every vector."""
    museum, gaps = world != "finds", []
    for v in np.unique(view):
        for k in np.unique(label[use]):
            mine = use & (label == k) & (view == v)
            if (mine & museum).sum() >= 3 and (mine & ~museum).sum() >= 3:
                gaps.append(x[mine & ~museum].mean(0) - x[mine & museum].mean(0))
    _, _, axes = np.linalg.svd(np.array(gaps), full_matrices=False)
    axes = axes[:many]
    x = x - (x @ axes.T) @ axes
    return x / np.linalg.norm(x, axis=1, keepdims=True)


out = []
new, new_x = pictures(SETTINGS["pasted"]) if SETTINGS.get("pasted") else ([], None)
if new:
    new_of, new_label = np.array([r["of"] for r in new]), np.array([r["label"] for r in new])
    new_view, new_turn = np.array([r["view"] for r in new]), np.array([int(r["name"].rsplit("-", 1)[1][0]) for r in new])
    print(len(new), "pasted pictures", round(time.time() - start), "s", flush=True)
for folder, stem in SETTINGS["runs"]:
    rows, raw = load(folder, stem)
    column = lambda k: np.array([r[k] for r in rows])  # noqa: B023, E731
    truth, view, world, role = (column(k) for k in ("label", "view", "world", "role"))
    trust, families = column("trust").astype(float), {r["label"]: r["family"] for r in table.values()}
    shared = wide.share(rows, SETTINGS["most"]) & (role == "teach")
    print(folder, stem, len(rows), "rows", round(time.time() - start), "s", flush=True)
    for arm in SETTINGS["arms"]:
        x, use, label = raw, shared.copy(), truth.copy()
        NAMES = sorted([*SPECIES, *arm.get("plus", [])])  # names that the arm may answer with
        check = (role == "check") & (world == "finds") & np.isin(truth, NAMES)
        away = (role == "check") & ~np.isin(truth, NAMES)
        for a, b in arm.get("same", {}).items():
            label[label == a] = b
        gone = np.isin(label, arm.get("away", []))
        use &= ~(gone & (world == "finds"))
        use &= ~(np.isin(label, arm.get("only_finds", [])) & (world != "finds"))
        if arm.get("project"):
            x = projected(x, label, view, world, use, arm["project"])
        t = [x[use], label[use], view[use], world[use], trust[use]]
        if arm.get("transplant"):
            few = [k for k in NAMES if ((label == k) & use & (world == "finds")).sum() < arm.get("few", 50) and ((label == k) & use & (world != "finds")).any()]
            y, names, sides = transplanted(x, label, view, world, use, few, arm["transplant"], np.random.default_rng(0))
            t = [np.concatenate([t[0], y]), *(np.concatenate([a, b]) for a, b in zip(t[1:], (names, sides, ["finds"] * len(y), [arm.get("trust", 0.5)] * len(y)), strict=True))]
        if arm.get("pasted"):  # so many pictures of every museum skull of the named species, as if found
            mine = np.isin(new_label, arm.get("only") or NAMES) & (new_turn < arm["pasted"]) & np.isin(new_of, column("name")[use])
            if arm.get("fewer_than"):
                count = {k: ((label == k) & use & (world == "finds")).sum() for k in NAMES}
                mine &= np.array([count.get(k, 0) < arm["fewer_than"] for k in new_label])
            if arm.get("without_plain"):  # the museum photographs themselves step back
                keep = ~(np.isin(t[1], np.unique(new_label[mine])) & (t[3] != "finds"))
                t = [a[keep] for a in t]
            n = int(mine.sum())
            t = [np.concatenate(p) for p in zip(t, (new_x[mine], new_label[mine], new_view[mine], np.array([arm.get("world", "finds")] * n), np.full(n, arm.get("trust", 0.5))), strict=True)]
        fitted = wide.fit(*t, **arm.get("fit", {}))
        found, other = wide.named(fitted, wide.scores(fitted, x[check]), NAMES)
        guess = np.array(NAMES)[found.argmax(1)]
        theirs, off = wide.named(fitted, wide.scores(fitted, x[away]), NAMES)
        row = dict(run=stem, arm=arm["name"], **wide.tally(truth[check], view[check], guess, families), **wide.refusal(found, other, theirs, off))
        row["each"] = {k: [int((guess[truth[check] == k] == k).sum()), int((truth[check] == k).sum()), int((guess[truth[check] != k] == k).sum())] for k in NAMES if (truth[check] == k).any()}
        row["watched"] = {k: row["each"][k] for k in SETTINGS["watch"] if k in row["each"]}
        out.append(row)
        np.savez(f"/kaggle/working/guess-{stem}-{arm['name']}.npz", guess=guess, truth=truth[check], view=view[check], name=column("name")[check])
        rest = [np.mean(guess[(truth[check] == k) & (view[check] == v)] == k) for v in ("below", "above", "side") for k in NAMES if k not in SETTINGS["three"] and ((truth[check] == k) & (view[check] == v)).sum() >= 5]
        row["others"] = float(np.mean(rest))
        print(f"{arm['name']:22} mean {row['mean']:.3f} others {row['others']:.3f} family {row['family']:.3f} right {row['right']} refused {row['refused']:.3f}",
              {k.split()[0][:2] + "." + k.split()[1][:5]: "/".join(map(str, v)) for k, v in row["watched"].items()}, round(time.time() - start), "s", flush=True)
json.dump(out, open("/kaggle/working/gap.json", "w"), indent=1)
