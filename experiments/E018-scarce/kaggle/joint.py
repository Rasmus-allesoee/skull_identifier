"""Two encoders answer together. Their vectors are laid end to end and named by one fit, so nothing is trained but the naming layer.

A tuned encoder is sharper on species with many finds, the encoder it started from carries museum skulls over better. An arm names the
runs it joins with their weights, the species whose finds are taken away and how pasted pictures teach.
"""

import csv
import glob
import json
import os
import time

import numpy as np

from skullbench import wide
from skullid.species import SPECIES

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
NAMES, SIDES = sorted(SPECIES), ("below", "above", "side")
table = {r["name"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/gap.csv", recursive=True)[0]))}
made = {r["name"]: r for f in glob.glob("/kaggle/input/**/pasted-*.csv", recursive=True) for r in csv.DictReader(open(f))}


def find(pattern):
    return glob.glob(f"/kaggle/input/**/{pattern}", recursive=True)[0]


def vectors(parts):
    """{name: row} and one matrix from [names file, vectors file] pairs."""
    where, rows = {}, []
    for names, file in parts:
        some, x = json.load(open(find(names))), np.load(find(file)).astype(np.float32)
        for i, n in enumerate(some):
            if n not in where and (n in table or n in made):
                where[n] = len(rows)
                rows.append(x[i])
    x = np.array(rows)
    return where, x / np.linalg.norm(x, axis=1, keepdims=True).clip(1e-6)


runs = {k: vectors(v) for k, v in SETTINGS["runs"].items()}
print({k: len(v[0]) for k, v in runs.items()}, round(time.time() - start), "s", flush=True)
out = []
for arm in SETTINGS["arms"]:
    used = arm["join"]
    common = set.intersection(*(set(runs[k][0]) for k in arm.get("over", used)))  # the same photographs for all that are compared
    names = sorted(common)
    x = np.concatenate([w**0.5 * runs[k][1][[runs[k][0][n] for n in names]] for k, w in used.items()], 1)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    rows = [table.get(n) or dict(made[n], world="finds", trust=str(arm.get("trust", 0.3)), role="pasted") for n in names]
    column = lambda k: np.array([r[k] for r in rows])  # noqa: B023, E731
    label, view, world, role, trust = column("label"), column("view"), column("world"), column("role"), column("trust").astype(float)
    away = np.isin(label, arm.get("away", []))
    use = (role == "teach") & ~(away & (world == "finds"))
    use &= wide.share(rows, SETTINGS["most"])
    if arm.get("pasted"):
        count = {k: int(((label == k) & use & (world == "finds")).sum()) for k in NAMES}
        turn = np.array([int(n.rsplit("-", 1)[1][0]) if n in made else 99 for n in names])
        few = np.array([count.get(k, 0) < 60 for k in label])
        source = {n for n, u in zip(names, use, strict=True) if u}
        use |= (role == "pasted") & (turn < arm["pasted"]) & few & np.array([made[n]["of"] in source if n in made else False for n in names])
    check = (role == "check") & (world == "finds") & np.isin(label, NAMES)
    others = (role == "check") & ~np.isin(label, NAMES)
    fitted = wide.fit(x[use], label[use], view[use], world[use], trust[use], **arm.get("fit", {}))
    found, other = wide.named(fitted, wide.scores(fitted, x[check]), NAMES)
    guess = np.array(NAMES)[found.argmax(1)]
    theirs, off = wide.named(fitted, wide.scores(fitted, x[others]), NAMES)
    truth, side = label[check], view[check]
    families = {r["label"]: r["family"] for r in table.values()}
    row = dict(arm=arm["name"], n=int(use.sum()), checked=int(check.sum()), **wide.tally(truth, side, guess, families), **wide.refusal(found, other, theirs, off))
    row["each"] = {k: [int((guess[truth == k] == k).sum()), int((truth == k).sum()), int((guess[truth != k] == k).sum())] for k in NAMES if (truth == k).any()}
    cells = [np.mean(guess[(truth == k) & (side == v)] == k) for v in SIDES for k in NAMES if k not in SETTINGS["three"] and ((truth == k) & (side == v)).sum() >= 5]
    row["others"], row["three"] = float(np.mean(cells)), sum(row["each"][k][0] for k in SETTINGS["three"])
    np.savez(f"/kaggle/working/guess-{arm['name']}.npz", guess=guess, truth=truth, view=side, name=np.array(names)[check], found=found, other=other)
    out.append(row)
    print(f"{arm['name']:30} mean {row['mean']:.3f} others {row['others']:.3f} three {row['three']} right {row['right']}/{row['checked']} refused {row['refused']:.3f}",
          {k.split()[0][:2] + "." + k.split()[1][:5]: "/".join(map(str, row["each"][k])) for k in SETTINGS["watch"]}, round(time.time() - start), "s", flush=True)
json.dump(out, open("/kaggle/working/joint.json", "w"), indent=1)
