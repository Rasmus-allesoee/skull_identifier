"""Read the confirmation table. Scores nothing, so it may run any number of times.

read15.py prints recall with intervals per arm, gains against E014, clear and hard photographs,
second guesses, stated against true certainty, and what happens to strangers.
"""

from collections import defaultdict
from math import comb

import numpy as np
from mix15 import ENOUGH, OLD, RESULTS

from skullbench.common import rows

DRAWS = 4000


def by_species(table, field="hit"):
    groups = defaultdict(list)
    for r in table:
        groups[r["truth"]].append(int(r[field]))
    return groups


def mean_of(groups, least=ENOUGH):
    return float(np.mean([np.mean(v) for v in groups.values() if len(v) >= least]))


def interval(groups, rng, least=ENOUGH):
    """Resample skulls within every species that counts."""
    held = [np.array(v) for v in groups.values() if len(v) >= least]
    draws = [np.mean([rng.choice(v, len(v)).mean() for v in held]) for _ in range(DRAWS)]
    return [round(float(v), 3) for v in np.percentile(draws, [2.5, 97.5])]


def sign(better, worse):
    """Two-sided sign test on the skulls that changed."""
    n, k = better + worse, max(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n)


if __name__ == "__main__":
    table, rng = rows(RESULTS / "confirmation.csv"), np.random.default_rng(15)
    arms = list(dict.fromkeys(r["arm"] for r in table))
    part = {a: [r for r in table if r["arm"] == a] for a in arms}
    first = {r["key"]: int(r["hit"]) for r in part["E014"] if r["listed"] == "1"}
    for arm, mine in part.items():
        known = [r for r in mine if r["listed"] == "1"]
        hit, kin = by_species(known), by_species(known, "family")
        print(f"\n{arm}: species {mean_of(hit):.3f} {interval(hit, rng)} family {mean_of(kin):.3f}",
              interval(kin, rng), "hits", sum(int(r["hit"]) for r in known), "of", len(known))
        two = [int(r["truth"] in (r["guess"], r["second"])) for r in known]
        print("  first or second", sum(two), "of", len(two))
        for q in ("clear", "hard"):
            some = [int(r["hit"]) for r in known if r["quality"] == q]
            print(" ", q, sum(some), "of", len(some))
        better = sum(int(r["hit"]) > first[r["key"]] for r in known)
        worse = sum(int(r["hit"]) < first[r["key"]] for r in known)
        print("  against E014 better", better, "worse", worse, f"p {sign(better, worse):.3f}")
        old = [r for r in known if r["truth"] in OLD]
        print("  old species", sum(int(r["hit"]) for r in old), "of", len(old))
        away = by_species([dict(r, off=1 - int(r["named"])) for r in known], "off")
        print(f"  listed finds turned away, species equal {mean_of(away, 1):.3f}, all",
              sum(map(sum, away.values())))
        for word, flag in (("taught", "1"), ("unknown", "0")):
            off = [r for r in mine if r["listed"] == "0" and r["taught"] == flag]
            caught = by_species([dict(r, off=1 - int(r["named"])) for r in off], "off")
            print(f"  strangers {word}: caught {sum(map(sum, caught.values()))} of {len(off)},",
                  f"species equal {mean_of(caught, 1):.3f}")
        for low, high in ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)):
            some = [r for r in known if low <= float(r["share"]) < high]
            if some:
                print(f"  stated {np.mean([float(r['share']) for r in some]):.2f} right",
                      f"{np.mean([int(r['hit']) for r in some]):.2f} of {len(some)}")
    last = part["E015"]
    print("\nmisses", [(r["truth"], r["guess"]) for r in last if r["listed"] == "1" and r["hit"] == "0"])
    names = defaultdict(list)
    for r in last:
        if r["listed"] == "0" and r["named"] == "1":
            names[r["truth"], "taught" if r["taught"] == "1" else "unknown"].append(r["guess"])
    for (k, word), got in sorted(names.items()):
        print(f"  {k} ({word})", sorted(got))
