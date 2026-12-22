"""Add each source to the Naturalis references, then test it left out and left in.

Out means tested on skulls from every other source. In means tested on its own skulls,
without the tested skull and everything by its observer.
"""

from collections import defaultdict

from inputs13 import RESULTS, SPECIES, five
from recipes13 import FAMILY, FOX, RECIPES, cosines, features, records, top

from skullbench.common import write
from skullbench.features import FRESH

NAMES = ("Smithsonian", "older museums", "older finds", "fresh finds", "fresh museums")


def group(r):
    fresh = r["set"] == FRESH
    if r["source"] == "iNaturalist":
        return "fresh finds" if fresh else "older finds"
    if r["source"] == "USNM":
        return "Smithsonian"
    return "fresh museums" if fresh else "older museums"


def owner(r):
    """Finds by one observer travel together. Museum skulls are their own unit."""
    return r["catalog"] if r["kind"] == "field" else r["key"]


def arms(others):
    """Name of the reference bank, and which outside skulls it lends to one tested skull."""
    yield "Naturalis only", lambda q: []
    for name in NAMES:
        pool = [r for r in others if group(r) == name]
        yield name, lambda q, pool=pool: [r for r in pool if owner(r) != owner(q)]
    yield "all, own source out", lambda q: [r for r in others if group(r) != group(q)]
    yield "all, own source in", lambda q: [r for r in others if owner(r) != owner(q)]


def predict(bank, tested, lookup, lend):
    """Tested skulls that share references are scored together."""
    batches = defaultdict(list)
    for q in tested:
        batches[tuple(r["key"] for r in lend(q))].append(q)
    for queries in batches.values():
        train = bank + lend(queries[0])
        for q, s in zip(queries, cosines(train, queries, lookup), strict=True):
            guess = top(s)
            family = FAMILY[guess] == FAMILY[q["label"]]
            yield dict(key=q["key"], kind=q["kind"], group=group(q), truth=q["label"]) | dict(
                guess=guess, hit=int(guess == q["label"]), family=int(family)
            )


if __name__ == "__main__":
    bank, others = records()
    table, detail = [], []
    for recipe in ("rgb", "black", "plain"):
        lookup = features(RECIPES[recipe], bank, others)
        base = None
        for name, lend in arms(others):
            rows = sorted(predict(bank, others, lookup, lend), key=lambda r: r["key"])
            base = base or rows
            detail += [dict(recipe=recipe, references=name) | r for r in rows]
            fresh = [r for r in rows if r["key"].startswith("13-")]
            species, family = five(fresh)
            loss = defaultdict(int)
            for a, b in zip(base, rows, strict=True):
                if b["key"].startswith("13-"):
                    loss[b["truth"]] += a["hit"] - b["hit"]
            row = dict(recipe=recipe, references=name, species=species, family=family)
            row |= dict(false_fox=sum(r["guess"] == FOX != r["truth"] for r in fresh))
            row |= dict(worst_loss=max(loss.values()))
            row |= {k: sum(r["hit"] for r in fresh if r["truth"] == k) for k in SPECIES}
            for part in NAMES:
                mine = [r for r in rows if r["group"] == part]
                row[part] = sum(r["hit"] for r in mine)
            table.append(row)
            print(f"{recipe:6}{name:20}", *(f"{v:.3f}" if isinstance(v, float) else v for v in list(row.values())[2:]))
    print("skulls per source", {k: sum(group(r) == k for r in others) for k in NAMES})
    write(RESULTS / "sources.csv", table)
    write(RESULTS / "source-predictions.csv", detail)
