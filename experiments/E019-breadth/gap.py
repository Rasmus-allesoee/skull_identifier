"""Do Blair's photographs and renderings bring back the foxes that an encoder never saw as finds?

Reads what kaggle/refit.py stored for gap-grey, whose teachers hold no find of a fox, badger or stone marten, and names the development finds among the 33 northern mammals.
gap.py FOLDER...      writes results/E019/gap.csv
gap.py pair ARM...    does the same for the development pair with all finds, against the arm half, and writes results/E019/sixteen.csv
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from skullid.species import SPECIES

HIDDEN = ("Vulpes vulpes", "Meles meles", "Martes foina")
ROWS = Path("runs/E018/gap-grey/gapgrey/names.json")


def main(*folders):
    rows = [r for r in json.loads(ROWS.read_text())["rows"] if r["role"] == "check"]
    truth = np.array([r["label"] for r in rows])
    use = np.array([r["world"] == "finds" for r in rows]) & np.isin(truth, list(SPECIES))
    out = []
    for path in (p for f in folders for p in sorted(Path(f).glob("*-gap-grey.npz"))):
        with np.load(path) as z:
            names, scores = z["names"].astype(str), z["scores"]
        if len(scores) != len(rows):
            raise ValueError(f"{path} was scored on other finds")
        short = np.isin(names, list(SPECIES))
        told = names[short][scores[:, short].argmax(1)]
        hit = told == truth
        each = {k: hit[use & (truth == k)].mean() for k in sorted(set(truth[use]))}
        row = dict(arm=path.name.removesuffix("-gap-grey.npz"), folder=path.parent.name)
        row |= {k: int(hit[use & (truth == k)].sum()) for k in HIDDEN}
        row |= dict(
            others=round(float(np.mean([v for k, v in each.items() if k not in HIDDEN])), 4),
            others_right=int(hit[use & ~np.isin(truth, HIDDEN)].sum()),
            others_called_fox=int((told[use & (truth != "Vulpes vulpes")] == "Vulpes vulpes").sum()),
            foxes_called=json.dumps(
                dict(Counter(told[use & (truth == "Vulpes vulpes") & ~hit].tolist()).most_common(4))
            ),
        )
        out.append(row)
        print(*(f"{k}={v}" for k, v in row.items()), flush=True)
    with open("results/E019/gap.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


def pair(*arms, few=20):
    """What the pair gains on the sixteen species of Blair and loses elsewhere, among the 33 and in the whole world with the place."""
    from mistakes import Bench
    from place import HOME
    from thin import Arm

    sixteen = {r["label"] for r in csv.DictReader(open("runs/E019/blair-see/blair.csv"))}
    b = Bench()
    with np.load(HOME / "seen-every.npz") as z:
        seen = {k: z[k] for k in z}
    rows = seen["rows"]
    truth, finds = b.truth[rows], b.finds[rows]
    theirs, north, out = np.isin(truth, list(sixteen)), np.isin(truth, list(SPECIES)), []
    for arm in ("half", *arms):
        a = Arm("runs/E019/thin", f"{arm}@{few}", seen, rows)
        k, s = a.pair(np.isin(a.names, list(SPECIES)))
        short = k[s.argmax(1)] == truth
        k, s = a.pair(np.ones(len(a.names), bool))
        plain, placed = (k[v.argmax(1)] == truth for v in (s, s + a.place(np.ones(len(k), bool))))
        row = dict(arm=arm, northern_33=int(short[finds & north].sum()))
        for name, hit in dict(alone=plain, place=placed).items():
            row |= {
                f"sixteen_{name}": int(hit[finds & theirs].sum()),
                f"northern_{name}": int(hit[finds & north].sum()),
                f"rest_{name}": int(hit[finds & ~north & ~theirs].sum()),
            }
        out.append(row)
        print(*(f"{x}={v}" for x, v in row.items()), flush=True)
        each = {x: int(placed[finds & (truth == x)].sum()) for x in sorted(sixteen)}
        print("  ", {x: f"{v}/{int((finds & (truth == x)).sum())}" for x, v in each.items()})
    print("finds:", int((finds & theirs).sum()), "of the sixteen,", int((finds & north).sum()), "northern,", int((finds & ~north & ~theirs).sum()), "others")  # fmt: skip
    with open("results/E019/sixteen.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    pair(*sys.argv[2:]) if sys.argv[1] == "pair" else main(*sys.argv[1:])
