"""Rank exact-name overlaps for manual review without merging counts across sources."""

import csv
from pathlib import Path

from skullaudit.report import csvout


def main():
    out = Path("runs/audit")

    def load(file):
        with (out / file).open() as f:
            reader = csv.reader(f)
            next(reader)
            return {r[0]: int(r[1]) for r in reader}

    a = load("naturalis-species.csv")
    b = load("species.csv")
    c = load("inat-species.csv")
    names = sorted(a, key=lambda k: (-min(a[k], c.get(k, 0)), -a[k], k))
    csvout(
        out / "overlap.csv",
        ["species", "naturalis_pairs", "gbif_other_proxies", "inat_observations"],
        ((k, a[k], b.get(k, 0), c.get(k, 0)) for k in names),
    )
    for n in (1, 5, 10, 20):
        print(
            n,
            "paired + field:",
            sum(min(a[k], c.get(k, 0)) >= n for k in names),
            "paired + other museums:",
            sum(min(a[k], b.get(k, 0)) >= n for k in names),
        )


if __name__ == "__main__":
    main()
