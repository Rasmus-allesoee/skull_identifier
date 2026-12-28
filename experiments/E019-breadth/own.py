"""The owner's skulls with the world list, told only that they come from Denmark, with and without the measured length. A private test, never a reference.

own.py see      describes the cut-outs once and keeps the vectors in runs. Needs .local/torch
own.py score    names them. Only species and answers are written to results
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from skullbench import own
from skullid.identify import MODEL, Identifier, answer, load
from skullid.place import Places
from skullid.species import world

KEPT, OUT = Path("runs/E019/own.npz"), Path("results/E019/own.csv")


def see():
    found = own.vectors(Identifier(MODEL))
    np.savez(KEPT, **{f"{skull}|{side}": x for skull, views in found.items() for side, x in views.items()})


def score():
    (fitted, settings), spot, rows = load(MODEL), Places().find("Denmark"), []
    with np.load(KEPT) as z:
        seen = {}
        for k in z.files:
            skull, side = k.split("|")
            seen.setdefault(skull, {})[side] = z[k]
    for r in json.loads(own.RECORDS.read_text()):
        truth = world()[r["label"]][0] if r["label"] in world() else r["label"]
        for views in own.VIEWS:
            if not all(v in seen[r["key"]] for v in views):
                continue
            x = [seen[r["key"]][v] for v in views]
            for place in ("none", "Denmark"):
                for mm in (None, r["length_mm"]):
                    found = answer(fitted, settings, x, mm, spot=spot if place != "none" else None)
                    guess = found.species[0][0]
                    rank, said, _ = found.sure_of or ("", "", 0)
                    rows.append(dict(skull=r["key"], truth=truth, on_the_list=int(r["label"] in world()), views=" + ".join(views), place=place, length="yes" if mm else "none", guess=guess, hit=int(guess == truth), says=rank, said=said or ""))
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for one in (True, False):
        for place in ("none", "Denmark"):
            for length in ("none", "yes"):
                some = [r for r in rows if (" + " not in r["views"]) == one and r["place"] == place and r["length"] == length]
                missed = sorted({(r["truth"], r["guess"]) for r in some if not r["hit"]})
                print("one photograph" if one else "several", place, "length", length, sum(r["hit"] for r in some), "of", len(some), missed)


if __name__ == "__main__":
    dict(see=see, score=score)[sys.argv[1]]()
