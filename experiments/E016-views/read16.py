"""Read the confirmation tables. Scores nothing, so it may run any number of times.

read16.py [--write]. Recall with intervals per view and arm on the thirty names that every arm knows, the
new names, single species, foxes, several photographs of one skull, certainty and strangers.
"""

import sys
from collections import Counter, defaultdict
from math import comb

import numpy as np
from confirm16 import JOINT, ONE
from mix16 import OLD, RESULTS

from skullbench.common import rows, write
from skullbench.north import THIRTY
from skullbench.sides import FEW, SIDES

DRAWS = 4000
LAST, FIRST = "E016", "E015 shipped"


def groups(table, field="hit"):
    out = defaultdict(list)
    for r in table:
        out[r["truth"]].append(int(r[field]))
    return out


def mean_of(found, least=FEW):
    values = [np.mean(v) for v in found.values() if len(v) >= least]
    return float(np.mean(values)) if values else float("nan")


def interval(parts, rng, least=FEW):
    """Resample skulls inside every species that counts, then average the views."""
    held = [[np.array(v) for v in g.values() if len(v) >= least] for g in parts]
    draws = [np.mean([np.mean([rng.choice(v, len(v)).mean() for v in g]) for g in held]) for _ in range(DRAWS)]
    return [round(100 * float(v)) for v in np.percentile(draws, [2.5, 97.5])]


def sign(better, worse):
    """Two-sided sign test on the photographs that changed."""
    n, k = better + worse, max(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n) if n else 1.0


if __name__ == "__main__":
    table, rng = rows(ONE), np.random.default_rng(16)
    for r in table:
        r["thirty"] = r["truth"] in THIRTY
    arms, summary = list(dict.fromkeys(r["arm"] for r in table)), []
    base = {r["key"]: int(r["hit"]) for r in table if r["arm"] == FIRST}
    for arm in arms:
        mine = [r for r in table if r["arm"] == arm and r["thirty"]]
        parts = {v: [r for r in mine if r["view"] == v] for v in SIDES}
        row = dict(arm=arm)
        for v, some in parts.items():
            hit, kin = groups(some), groups(some, "family")
            row |= {f"{v}_species": mean_of(hit), f"{v}_family": mean_of(kin)}
            row |= {f"{v}_hits": sum(int(r["hit"]) for r in some), f"{v}_photographs": len(some)}
            row[f"{v}_counted"] = sum(len(x) >= FEW for x in hit.values())
            better = sum(int(r["hit"]) > base[r["key"]] for r in some)
            worse = sum(int(r["hit"]) < base[r["key"]] for r in some)
            row |= {f"{v}_won": better, f"{v}_lost": worse}
            print(f"{arm:30}{v:6} species {row[f'{v}_species']:.3f} {interval([hit], rng)} family {row[f'{v}_family']:.3f}",
                  f"hits {row[f'{v}_hits']}/{len(some)} won {better} lost {worse} p {sign(better, worse):.4f}")
        row["mean_species"] = float(np.mean([row[f"{v}_species"] for v in SIDES]))
        row["mean_family"] = float(np.mean([row[f"{v}_family"] for v in SIDES]))
        two = sum(r["truth"] in (r["guess"], r["second"]) for r in mine)
        row |= dict(first_or_second=two, photographs=len(mine))
        print(f"{'':30}mean   species {row['mean_species']:.3f} {interval([groups(p) for p in parts.values()], rng)}",
              f"family {row['mean_family']:.3f} first or second {two}/{len(mine)}")
        summary.append(row)
        for q in ("clear", "hard"):
            some = [int(r["hit"]) for r in mine if r["quality"] == q]
            print(f"{'':30}{q} {sum(some)}/{len(some)}", end=" ")
        old = [r for r in mine if r["truth"] in OLD]
        print("old species", sum(int(r["hit"]) for r in old), "of", len(old))
    detail = []
    for v in SIDES:
        for k in sorted({r["truth"] for r in table if r["listed"] == "1"}):
            row = dict(view=v, species=k)
            for arm in arms:
                some = [r for r in table if (r["arm"], r["view"], r["truth"]) == (arm, v, k)]
                row["photographs"] = len(some)
                row[arm] = sum(int(r["hit"]) for r in some)
            mine = [r for r in table if (r["arm"], r["view"]) == (LAST, v)]
            row["family"] = sum(int(r["family"]) for r in mine if r["truth"] == k)
            row["false_alarms"] = sum(r["guess"] == k and r["hit"] == "0" for r in mine if r["listed"] == "1")
            if row["photographs"]:
                detail.append(row)
    print("\nspecies, E015 shipped -> before the repairs -> E016 of photographs, family")
    for k in sorted({r["species"] for r in detail}):
        some = {r["view"]: r for r in detail if r["species"] == k}
        cells = [f"{some[v][FIRST]}>{some[v][arms[2]]}>{some[v][LAST]}/{some[v]['photographs']} f{some[v]['family']}" if v in some else "-" for v in SIDES]
        print(f"  {k:26}", *(c.ljust(22) for c in cells))
    for k in ("Vulpes vulpes", "Canis familiaris", "Nyctereutes procyonoides"):
        for v in SIDES:
            print(" ", k, v, *(dict(Counter(r["guess"] for r in table if (r["arm"], r["truth"], r["view"]) == (a, k, v))) for a in (arms[2], LAST)))
    joint = rows(JOINT)
    single = {(r["arm"], r["skull"], r["view"]): r for r in table}
    pairs = []
    print("\nseveral photographs")
    for arm in (FIRST, arms[2], LAST):
        for views in sorted({r["views"] for r in joint}, key=lambda s: (s.count("+"), s)):
            some = [r for r in joint if r["arm"] == arm and r["views"] == views and r["listed"] == "1"]
            if arm == FIRST:
                some = [r for r in some if r["truth"] in THIRTY]
            row = dict(arm=arm, views=views, skulls=len(some), together=sum(int(r["hit"]) for r in some))
            row["family"] = sum(int(r["family"]) for r in some)
            for v in views.split(" + "):
                row["alone_" + v] = sum(int(single[arm, r["skull"], v]["hit"]) for r in some)
            pairs.append(row)
            print(" ", row)
    print("\nstrangers")
    refusal = []
    for arm in (FIRST, LAST):
        mine = [r for r in table if r["arm"] == arm]
        known = [r for r in mine if r["listed"] == "1" and (arm == LAST or r["thirty"])]
        away = groups([r | dict(off=1 - int(r["named"])) for r in known], "off")
        row = dict(arm=arm, listed=len(known), turned_away=sum(map(sum, away.values())), turned_away_even=mean_of(away, 1))
        wrongly = [r for r in known if r["named"] == "0"]
        row["turned_away_but_right"] = sum(int(r["hit"]) for r in wrongly)
        for word, flag in (("taught", "1"), ("unknown", "0")):
            for v in ("all", *SIDES):
                off = [r for r in mine if r["listed"] == "0" and r["taught"] == flag and v in ("all", r["view"])]
                caught = groups([r | dict(off=1 - int(r["named"])) for r in off], "off")
                row |= {f"{word}_{v}": f"{sum(map(sum, caught.values()))}/{len(off)}"}
                if v == "all":
                    row[f"{word}_even"] = mean_of(caught, 1)
        refusal.append(row)
        print(" ", {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()})
    names = defaultdict(Counter)
    for r in table:
        if r["arm"] == LAST and r["listed"] == "0" and r["named"] == "1":
            names[r["truth"], "taught" if r["taught"] == "1" else "unknown"][r["guess"]] += 1
    for (k, word), got in sorted(names.items()):
        print(f"  {k} ({word})", dict(got))
    some = [r for r in joint if r["arm"] == LAST and r["listed"] == "0" and r["all_views"] == "1"]
    print("  strangers from several sides named together", sum(int(r["named"]) for r in some), "of", len(some))
    print("\ncertainty")
    mine = [r for r in table if r["arm"] == LAST and r["listed"] == "1"]
    for low, high in ((0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)):
        part = [r for r in mine if low <= float(r["share"]) / (1 - float(r["other"])) < high]
        if part:
            stated = np.mean([float(r["share"]) / (1 - float(r["other"])) for r in part])
            print(f"  stated {stated:.2f} right {np.mean([int(r['hit']) for r in part]):.2f} of {len(part)}")
    side = [r for r in table if r["arm"] == LAST]
    print("  view recognised", sum(r["seen"] == r["view"] for r in side), "of", len(side))
    print("  false names", Counter(r["guess"] for r in mine if r["hit"] == "0").most_common(10))
    if "--write" in sys.argv:
        write(RESULTS / "summary.csv", summary)
        write(RESULTS / "species.csv", detail)
        fields = ["arm", "views", "skulls", "together", "family", *("alone_" + v for v in SIDES)]
        write(RESULTS / "joint.csv", [{k: r.get(k, "") for k in fields} for r in pairs])
        write(RESULTS / "strangers.csv", refusal)
