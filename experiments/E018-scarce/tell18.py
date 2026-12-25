"""Read the confirmation tables of E018. Scores nothing, so it may run any number of times.

tell18.py [--rehearse] [--write]. Two figures decide what is claimed, the mean over all species and the scarce species pooled, for finds and for
collections apart. The pooled figure counts skulls as well as photographs, since one skull may lie there from three sides.
"""

import sys
from collections import defaultdict

import numpy as np
from confirm18 import COLLECTIONS, FINDS, JOINT, ONE, REHEARSAL, RESULTS, STRANGERS
from freeze18 import SCARCE

from skullbench.common import rows, write
from skullbench.confirm import wilson
from skullbench.tell import by_species, certainty, headline, sign, strangers, together

LAST, BASE = "E018", "E017 shipped"
WORDS = {FINDS: "finds", COLLECTIONS: "collections", STRANGERS: "strangers", "development": "development"}


def pooled(table):
    """All scarce species together. A skull counts with the share of its photographs that are right."""
    out = []
    for part in dict.fromkeys(r["part"] for r in table):
        held = {a: {r["at"]: r for r in table if (r["arm"], r["part"]) == (a, part) and r["truth"] in SCARCE} for a in (LAST, BASE)}
        for a, mine in held.items():
            if not mine:
                continue
            skull = defaultdict(list)
            for r in mine.values():
                skull[r["skull"]].append(int(r["hit"]))
            right = sum(int(r["hit"]) for r in mine.values())
            low, high = wilson(sum(np.mean(v) for v in skull.values()), len(skull))
            row = dict(part=part, arm=a, photographs=len(mine), right=right, skulls=len(skull), share=float(np.mean([np.mean(v) for v in skull.values()])))
            row |= dict(low=low, high=high, family=sum(int(r["family"]) for r in mine.values()))
            out.append(row)
            print("  ", {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()})
        change = [int(r["hit"]) - int(held[BASE][k]["hit"]) for k, r in held[LAST].items()]
        won, lost = change.count(1), change.count(-1)
        if held[LAST]:
            print(f"   {part}: won {won} lost {lost} p {sign(won, lost):.1e}")
    return out


if __name__ == "__main__":
    folder = REHEARSAL if "--rehearse" in sys.argv else RESULTS
    table, joint = ([r | dict(part=WORDS[r["set"]]) for r in rows(folder / name)] for name in (ONE, JOINT))
    summary = headline([r for r in table if r["part"] != "strangers"], np.random.default_rng(18), LAST, (BASE,))
    print("\nscarce species together")
    scarce = pooled(table)
    print("\nspecies")
    detail = by_species(table, LAST)
    print("\ntwo photographs of one skull")
    pairs = together(table, joint)
    print("\nstrangers")
    away = strangers(table, joint, LAST)
    print("\nstated and right")
    certainty(table)
    if "--write" in sys.argv:
        for name, some in (("summary", summary), ("scarce", scarce), ("species", detail), ("joint", pairs), ("strangers", away)):
            write(folder / f"{name}.csv", some)
