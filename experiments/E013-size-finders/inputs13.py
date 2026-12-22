"""Fresh skulls with Naturalis references only: RGB crop against skull-on-black."""

import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

from recipes13 import FAMILY, FOX, RECIPES, cosines, features, records, top

from skullbench.common import write
from skullbench.features import FRESH

RESULTS = Path("results/E013")
SNAPSHOT = "2024-05-01"
SPECIES = ("Vulpes vulpes", "Martes foina", "Martes martes", "Sciurus vulgaris", "Mustela nivalis")


def wilson(hits, n, z=1.96):
    if not n:
        return 0.0, 1.0
    p, q = hits / n, z * z / n
    middle, half = p + q / 2, z * math.sqrt(p * (1 - p) / n + q / 4 / n)
    return (middle - half) / (1 + q), (middle + half) / (1 + q)


def five(rows):
    """The frozen score. Finds for four species, museums and finds for the weasel."""
    cells = defaultdict(list)
    for r in rows:
        if r["truth"] == "Mustela nivalis" or r["kind"] == "field":
            cells[r["truth"]].append(r)
    if set(cells) != set(SPECIES):
        raise ValueError("Missing species")
    return tuple(mean(mean(r[k] for r in v) for v in cells.values()) for k in ("hit", "family"))


def paired(a, b):
    """Wins and losses of b over a, with a two-sided exact sign test."""
    won = sum(y["hit"] > x["hit"] for x, y in zip(a, b, strict=True))
    lost = sum(y["hit"] < x["hit"] for x, y in zip(a, b, strict=True))
    n = won + lost
    tail = sum(math.comb(n, k) for k in range(max(won, lost), n + 1)) / 2**n
    return won, lost, min(1.0, 2 * tail)


def predict(recipe, bank, others, tested):
    lookup = features(RECIPES[recipe], bank, others)
    for r, s in zip(tested, cosines(bank, tested, lookup), strict=True):
        guess = top(s)
        yield dict(
            recipe=recipe,
            key=r["key"],
            kind=r["kind"],
            source=r["source"],
            quality=r["quality"],
            grade=r["grade"],
            after_snapshot=r["kind"] == "field" and r["created"] >= SNAPSHOT,
            truth=r["label"],
            guess=guess,
            hit=int(guess == r["label"]),
            family=int(FAMILY[guess] == FAMILY[r["label"]]),
        )


if __name__ == "__main__":
    bank, others = records()
    tested = [r for r in others if r["set"] == FRESH]
    runs = {k: list(predict(k, bank, others, tested)) for k in RECIPES}
    table = []
    for name, rows in runs.items():
        for part, keep in (
            ("all", lambda r: True),
            ("clear", lambda r: r["quality"] == "clear"),
            ("hard", lambda r: r["quality"] == "hard"),
            ("research grade", lambda r: r["grade"] == "research"),
            ("after snapshot", lambda r: r["after_snapshot"]),
        ):
            for kind in ("field", "collection"):
                for label in sorted({r["truth"] for r in rows}):
                    mine = [r for r in rows if (r["kind"], r["truth"]) == (kind, label) and keep(r)]
                    if mine:
                        hits = sum(r["hit"] for r in mine)
                        low, high = wilson(hits, len(mine))
                        row = dict(recipe=name, part=part, kind=kind, truth=label, n=len(mine))
                        row |= dict(species=hits, family=sum(r["family"] for r in mine))
                        table.append(row | dict(low=low, high=high))
        species, family = five(rows)
        fox = sum(r["guess"] == FOX != r["truth"] for r in rows)
        print(f"{name:10} species {species:.3f} family {family:.3f} false foxes {fox}")
    for r in table:
        if r["part"] == "all" or r["recipe"] in ("rgb", "black"):
            print(json.dumps(list(r.values())[:7]))
    print("rgb to black, won, lost, p", paired(runs["rgb"], runs["black"]))
    print("reference to rgb", paired(runs["reference"], runs["rgb"]))
    RESULTS.mkdir(parents=True, exist_ok=True)
    write(RESULTS / "predictions.csv", [r for rows in runs.values() for r in rows])
    write(RESULTS / "species.csv", table)
