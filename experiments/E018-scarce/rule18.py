"""Does pasting pass? Counts finds of fox, badger and stone marten that museum skulls lose and pasted ones bring back.

python rule18.py FOLDER... reads names.json and check-1.0.npz of each run and gap.csv, all in runs/E018.
"""

import csv
import json
import sys

import numpy as np

from skullid.species import SPECIES

THREE = ("Vulpes vulpes", "Meles meles", "Martes foina")
NAMES = sorted(SPECIES)
table = {r["name"]: r for r in csv.DictReader(open("runs/E018/upload/gap/gap.csv"))}


def named(folder, amount="1.0"):
    """Truth, view and answer for every find of a listed species in one run."""
    z = np.load(f"runs/E018/{folder}/check-{amount}.npz")
    names = json.load(open(f"runs/E018/{folder}/names.json"))
    rows = [table[names[i]] for i in z["rows"]]
    keep = np.array([r["world"] == "finds" and r["label"] in NAMES for r in rows])
    rows = [r for r, k in zip(rows, keep, strict=True) if k]
    return np.array([r["name"] for r in rows]), np.array([r["label"] for r in rows]), np.array([r["view"] for r in rows]), np.array(NAMES)[z["inside"][keep].argmax(1)]


def others(truth, view, guess):
    """Mean recall over the other species with at least five finds from a view."""
    cells = [(k, v) for v in ("below", "above", "side") for k in NAMES if k not in THREE and ((truth == k) & (view == v)).sum() >= 5]
    return float(np.mean([(guess[(truth == k) & (view == v)] == k).mean() for k, v in cells]))


if __name__ == "__main__":
    runs = {f: named(f) for f in sys.argv[1:]}
    print(f"{'':24}" + "".join(f"{f[-14:]:>16}" for f in runs))
    print(f"{'others':24}" + "".join(f"{others(*r[1:]):16.3f}" for r in runs.values()))
    for k in NAMES:
        cells = [f"{int((g[t == k] == k).sum())}/{int((t == k).sum())} +{int((g[t != k] == k).sum())}" for _, t, _, g in runs.values()]
        print(f"{k:24}" + "".join(f"{c:>16}" for c in cells))
