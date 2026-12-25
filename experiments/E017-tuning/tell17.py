"""Read the confirmation tables. Scores nothing, so it may run any number of times.

tell17.py [--rehearse] [--write]. Recall with intervals per set, view and arm, single species, two photographs of one skull,
certainty and strangers. Fresh photographs and the test of E016 are never mixed in one number without saying so.
"""

import sys

import numpy as np
from confirm17 import AGAIN, JOINT, ONE, REHEARSAL, RESULTS
from freeze17 import LISTED, STRANGERS

from skullbench.common import rows, write
from skullbench.tell import by_species, certainty, headline, strangers, together

LAST, BASES = "E017", ("E016 shipped", "untrained")
WORDS = {LISTED: "fresh", STRANGERS: "fresh", AGAIN[0]: "E016 again", AGAIN[1]: "E016 again", "development": "development"}


if __name__ == "__main__":
    folder = REHEARSAL if "--rehearse" in sys.argv else RESULTS
    table, joint = ([r | dict(part=WORDS[r["set"]]) for r in rows(folder / name)] for name in (ONE, JOINT))
    summary = headline(table, np.random.default_rng(17), LAST, BASES)
    print("\nspecies")
    detail = by_species(table, LAST)
    print("\ntwo photographs of one skull")
    pairs = together(table, joint)
    print("\nstrangers")
    away = strangers(table, joint, LAST)
    print("\nstated and right")
    certainty(table)
    if "--write" in sys.argv:
        for name, some in (("summary", summary), ("species", detail), ("joint", pairs), ("strangers", away)):
            write(folder / f"{name}.csv", some)
