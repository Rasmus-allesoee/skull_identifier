"""What one run got right, by species and view, for finders, museum skulls and strangers.

read17.py FOLDER [FILE]. FOLDER holds names.json and a check file of a run, and the teaching table names the photographs.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from places17 import shared
from teach17 import TABLE

from skullbench import wide
from skullbench.common import rows
from skullbench.sides import SIDES
from skullid.species import SPECIES

DOGS = ("Vulpes vulpes", "Canis familiaris", "Nyctereutes procyonoides")
SMALL = ("Mustela nivalis", "Mustela erminea", "Mustela putorius", "Neogale vison", "Martes martes", "Martes foina")


def load(folder, file):
    """Rows that measure, with the best listed name, its score and the score of all other mammals."""
    known = {r["name"]: r for r in rows(TABLE)}
    held = np.load(Path(folder) / file)
    names, listed = json.loads((Path(folder) / "names.json").read_text()), np.array(sorted(SPECIES))
    out, twice = [], shared()  # skulls that somebody else also photographed say nothing about new ones
    for i, inside, outside in zip(held["rows"], held["inside"], held["outside"], strict=True):
        if names[i] in twice:
            continue
        out.append(known[names[i]] | dict(guess=listed[inside.argmax()], score=inside.max(), other=outside))
    return out


def finds(found):
    return [r for r in found if r["label"] in SPECIES and r["world"] == "finds"]


def report(found, families):
    mine = finds(found)
    column = lambda k: [r[k] for r in mine]  # noqa: E731
    total = wide.tally(column("label"), column("view"), column("guess"), families)
    print({k: round(v, 4) for k, v in total.items()}, "of", len(mine))
    table, wrong = defaultdict(Counter), defaultdict(Counter)
    for r in mine:
        table[r["label"]][r["view"], r["guess"] == r["label"]] += 1
        if r["guess"] != r["label"]:
            wrong[r["label"]][r["guess"]] += 1
    for k in sorted(table):
        c = table[k]
        cells = [f"{c[v, True]:3}/{c[v, True] + c[v, False]:<3}" for v in SIDES]
        print(f"{k:26}", *cells, " ", ", ".join(f"{a} {n}" for a, n in wrong[k].most_common(4)))
    museum = defaultdict(list)
    for r in found:
        if r["label"] in SPECIES and r["world"] != "finds":
            museum[r["label"]].append(r["guess"] == r["label"])
    print("museums", {k: f"{sum(v)}/{len(v)}" for k, v in sorted(museum.items())})
    gap = np.array([r["other"] - r["score"] for r in mine])
    margin = np.quantile(gap, 0.9)
    strange = [r for r in found if r["label"] not in SPECIES]
    for what, some in (("taught genera", False), ("genera never taught", True)):
        theirs = [r["other"] - r["score"] > margin for r in strange if (r["role_known"] is False) == some]
        print("strangers of", what, f"{sum(theirs)}/{len(theirs)} refused when a tenth of the finds is turned away")
    return total


if __name__ == "__main__":
    folder, file = sys.argv[1], sys.argv[2] if sys.argv[2:] else "check-1.0.npz"
    table = rows(TABLE)
    taught = {r["genus"] for r in table if r["role"] == "teach"}
    found = load(folder, file)
    for r in found:
        r["role_known"] = r["genus"] in taught
    report(found, {r["label"]: r["family"] for r in table})
