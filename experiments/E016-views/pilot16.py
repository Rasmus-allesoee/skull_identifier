"""Do close-ups help from above and from the side? A cheap answer on DINOv2-S before BioCLIP 2.

pilot16.py embed | score. Only new references of the views in question, no renderings and no trained
layer. Every view gets its own averages, always without the tested finder.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from skullaudit.views import Glance
from skullbench import sets, sides
from skullbench.features import VIEWS, WEIGHTS
from skullid import whiten, worlds
from skullid.crop import closeups
from skullid.species import SPECIES
from skullid.whiten import unit

STORE = Path("runs/E016/pilot.jsonl")


def embed():
    records, crops, _ = sets.load(VIEWS)
    done = {json.loads(line)["key"] for line in STORE.open()} if STORE.exists() else set()
    encode = Glance(WEIGHTS["dinov2-s"], 2, 224)
    with STORE.open("a") as f:
        for r in records:
            if r["view"] != "below" and r["key"] not in done:
                im = crops[r["key"]]
                x = encode([im, *closeups(im)])
                f.write(json.dumps(dict(key=r["key"], x=x.round(4).tolist())) + "\n")


def recall(rows, x):
    """Mean species recall of whitened averages, species with at least five finds."""
    labels, folds = np.array([r["label"] for r in rows]), np.array([sides.fold(r) for r in rows])
    hit = defaultdict(list)
    for n in range(sides.FOLDS):
        train = folds != n
        inside = np.zeros((x.shape[1],) * 2)
        names = np.unique(labels[train])
        for k in names:
            gap = x[train & (labels == k)] - x[train & (labels == k)].mean(0)
            inside += gap.T @ gap / max(len(gap) - 1, 1) / len(names)
        size = len(inside)
        inside = 0.4 * inside + 0.6 * np.trace(inside) / size * np.eye(size)
        values, axes = np.linalg.eigh(inside)
        centre = np.mean([x[train & (labels == k)].mean(0) for k in names], 0)
        z = whiten.apply((centre, (axes / np.sqrt(values)) @ axes.T), x)
        means = unit(np.stack([z[train & (labels == k)].mean(0) for k in names]))
        for i in np.flatnonzero(~train):
            hit[labels[i]].append(names[int((means @ z[i]).argmax())] == labels[i])
    return mean(mean(v) for v in hit.values() if len(v) >= 5), sum(map(sum, hit.values())), len(rows)


if __name__ == "__main__":
    if sys.argv[1] == "embed":
        embed()
        sys.exit()
    found = {r["key"]: np.array(r["x"]) for r in map(json.loads, STORE.open())}
    rows = [r for r in sets.records_of(VIEWS) if r["key"] in found and r["label"] in SPECIES]
    for side in ("above", "side"):
        mine = [r for r in rows if r["view"] == side]
        whole = unit(np.array([found[r["key"]][0] for r in mine]))
        near = [unit(np.array([found[r["key"]][i] for r in mine])) for i in (1, 2)]
        for name, x in (("whole", whole), ("with close-ups", worlds.blend(whole, near))):
            print(side, name, [round(float(v), 3) for v in recall(mine, x)])
