"""May the tool cut skulls out in a faster way? Reads what kaggle/cutters.py stored and applies the rule of protocol.md: at most half a point fewer right names.

cuts.py crops FULL... -- WAY FOLDER [WAY FOLDER ...]   FULL are the fetched parts of cut-full, WAY one of the faster outlines. Writes results/E019/cuts.csv
cuts.py whole WAY FOLDER [WAY FOLDER ...]              the pass that looks for the skull in the whole photograph. Writes results/E019/cuts-whole.csv
Run with PYTHONPATH=src:experiments/E019-breadth .local/museum/bin/python
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from boxes import RUNS, joined, layer, told, unit
from eight import OUT, Finds, beside, named

from skullid.crop import overlap
from skullid.species import SPECIES

LOST, BOTH = 0.5, 0.65  # points, and the overlap below which the tool looks at both places
EYES = ("grey", "free-a")  # the order in which kaggle/cutters.py stores them


def write(name, out):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


def cuts(folder):
    with np.load(Path(folder) / "cuts.npz") as z:
        return {str(n): (v, b, np.unpackbits(o, axis=-1)) for n, v, b, o in zip(z["names"], z["vectors"], z["believed"], z["outlines"], strict=True)}


def photographs():
    """How both light eyes see the photographs themselves, which no outline changes."""
    out = []
    for eye in EYES:
        with np.load(f"runs/E019/light-{eye}/light.npz") as z:
            out.append({str(n): v[0] for n, v in zip(z["names"], z["vectors"], strict=True)})
    return out


def crops(*said):
    split = said.index("--")
    full = {k: v for folder in said[:split] for k, v in cuts(folder).items()}
    ways = dict(zip(said[split + 1 :: 2], said[split + 2 :: 2], strict=True))
    seen, out = photographs(), []
    with np.load("runs/E019/layer-grey/half-grey.npz") as z:
        listed = z["names"]

    def scores(made, files):
        some = {}
        for i, eye in enumerate(EYES):
            photo = np.stack([seen[i][n] for n in files]).astype(np.float32)
            alone = np.stack([made[n][0][i] if made[n][1] else photo[j] for j, n in enumerate(files)]).astype(np.float32)
            some[eye] = named(eye, np.stack([photo, alone], 1), listed)
        return some

    for way, folder in ways.items():
        made = cuts(folder)
        files = sorted(set(made) & set(full))
        a, b = (np.stack([x[n][2].ravel() for n in files]).astype(bool) for x in (full, made))
        same = (a & b).sum(1) / (a | b).sum(1).clip(1)
        finds = Finds(files, listed)
        before, after = finds.right(scores(full, files)), finds.right(scores(made, files))
        rows = [dict(way=way, **beside(k, before[k], after[k], other="fast")) for k in before]
        rule = {r["what"]: r["points"] for r in rows}
        holds = rule["all_place"] >= -LOST and rule["northern_33"] >= -LOST
        print(
            way,
            len(files),
            "finds, overlap",
            same.mean().round(3),
            "below 0.8:",
            int((same < 0.8).sum()),
            "believed",
            [sum(x[n][1] for n in files) for x in (full, made)],
            "HOLDS" if holds else "FAILS",
        )
        print(*rows, sep="\n")
        out += [dict(r, holds=holds) for r in rows]
    write("cuts.csv", out)


def looked(rows, made, s, again=None):
    """The scores of the tool, which looks at both places where the two outlines disagree. Without again it is the tool of today."""
    at = {(r["id"], r["way"]): i for i, r in enumerate(made)}
    out, both = [], 0
    for r in rows:
        old, cut = (at[r["id"], way] for way in ("u2", "cut"))
        size = [0, 0, int(made[old]["width"]), int(made[old]["height"])]
        found = json.loads(made[cut]["box"] if again is None else r["box"]) or size
        here = s[cut] if again is None or r["described"] == "" else again[int(r["described"])]
        apart = overlap(json.loads(made[old]["box"]) or size, found) < BOTH
        out.append((s[old] + here) / 2 if apart else s[old])
        both += apart
    print(len(rows), "photographs, both places looked at in", both)
    return np.array(out)


def whole(*said):
    made, names, s = told()
    about = {r["id"]: r for r in csv.DictReader(open("runs/E019/upload/boxes/boxes.csv"))}
    short, out = np.isin(names, list(SPECIES)), []
    for way, folder in zip(said[::2], said[1::2], strict=True):
        rows = list(csv.DictReader(open(Path(folder) / "whole.csv")))
        with np.load(Path(folder) / "whole.npz") as z:
            v = z["vectors"].astype(np.float32)
        x = {eye: unit(unit(v[:, i, 0]) + unit(v[:, i, 1])) for i, eye in enumerate(EYES)}
        again = joined({run: layer(run, x[run])[1] for run in RUNS}, names)
        truth = np.array([about[r["id"]]["label"] for r in rows])
        known, north = np.isin(truth, names), np.isin(truth, list(SPECIES))
        a, b = looked(rows, made, s), looked(rows, made, s, again)
        near = [(names[short][x[:, short].argmax(1)] == truth)[north] for x in (a, b)]
        every = [(names[x.argmax(1)] == truth)[known] for x in (a, b)]
        some = [dict(way=way, **beside(k, *v, other="fast")) for k, v in (("northern_33", near), ("all_names", every))]
        holds = all(r["points"] >= -LOST for r in some)
        print(way, "another box in", sum(r["described"] != "" for r in rows), "HOLDS" if holds else "FAILS")
        print(*some, sep="\n")
        out += [dict(r, holds=holds) for r in some]
    write("cuts-whole.csv", out)


if __name__ == "__main__":
    dict(crops=crops, whole=whole)[sys.argv[1]](*sys.argv[2:])
