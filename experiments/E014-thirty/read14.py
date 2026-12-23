"""Read the confirmation from several sides. Only looks at the stored result, fits nothing."""

import csv
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from skullbench.north import THIRTY as SPECIES

RESULTS = Path("results/E014")


def load(name="confirmation"):
    with (RESULTS / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def macro(rows, column, least=5):
    groups = defaultdict(list)
    for r in rows:
        groups[r["truth"]].append(int(r[column]))
    return mean(mean(v) for v in groups.values() if len(v) >= least)


def sign_test(better, worse):
    """Two-sided chance of a split at least this uneven if neither were better."""
    n, k = better + worse, max(better, worse)
    return min(1, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2**n)


if __name__ == "__main__":
    rows = load()
    arms = {a: [r for r in rows if r["arm"] == a] for a in ("E014", "E013")}
    listed = {a: [r for r in v if r["truth"] in SPECIES] for a, v in arms.items()}
    for a, v in listed.items():
        finds = [r for r in v if r["kind"] == "field"]
        two = [r["truth"] in (r["guess"], r["second"]) for r in finds]
        print(a, "finds", len(finds), "species", round(macro(finds, "hit"), 3), "family",
              round(macro(finds, "family"), 3), "pooled", sum(int(r["hit"]) for r in finds),
              "in the first two", sum(two), "family pooled", sum(int(r["family"]) for r in finds))
        for q in ("clear", "hard"):
            mine = [r for r in finds if r["quality"] == q]
            print("  ", q, sum(int(r["hit"]) for r in mine), "of", len(mine), "family",
                  sum(int(r["family"]) for r in mine))
        museum = [r for r in v if r["kind"] != "field"]
        for k in sorted({r["truth"] for r in museum}):
            mine = [r for r in museum if r["truth"] == k]
            print("   Naturalis", k, sum(int(r["hit"]) for r in mine), "of", len(mine),
                  Counter(r["guess"] for r in mine if r["hit"] == "0"))
    both = [(a, b) for a, b in zip(listed["E014"], listed["E013"], strict=True) if a["kind"] == "field"]
    for column in ("hit", "family"):
        up = sum(a[column] > b[column] for a, b in both)
        down = sum(a[column] < b[column] for a, b in both)
        print(column, "gained", up, "lost", down, "p", round(sign_test(up, down), 3))
    finds = [r for r in listed["E014"] if r["kind"] == "field"]
    print("wrong pairs", Counter((r["truth"], r["guess"]) for r in finds if r["hit"] == "0").most_common(12))
    print("false names", Counter(r["guess"] for r in finds if r["hit"] == "0").most_common(8))
    away = [r for r in arms["E014"] if r["truth"] not in SPECIES]
    for k in sorted({r["truth"] for r in away}):
        mine = [r for r in away if r["truth"] == k]
        print("stranger", k, len(mine), "named", sum(int(r["accepted"]) for r in mine), "right family",
              sum(int(r["family"]) for r in mine), dict(Counter(r["guess"] for r in mine)))
    print("listed finds accepted", sum(int(r["accepted"]) for r in finds), "of", len(finds),
          "strangers accepted", sum(int(r["accepted"]) for r in away), "of", len(away))
    print("stated share against the truth")
    for low, high in ((0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)):
        mine = [r for r in finds if low <= float(r["share"]) < high]
        if mine:
            print(f"  {low:.1f}-{min(high, 1):.1f} n={len(mine):3} stated {mean(float(r['share']) for r in mine):.2f}"
                  f" right {mean(int(r['hit']) for r in mine):.2f} family {mean(int(r['family']) for r in mine):.2f}"
                  f" strangers {sum(low <= float(r['share']) < high for r in away)}")
