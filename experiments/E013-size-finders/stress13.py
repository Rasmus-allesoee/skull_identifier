"""The chosen mixture under harder conditions. Observers stay out throughout."""

from itertools import product
from statistics import mean

import numpy as np
from inputs13 import RESULTS, SNAPSHOT, wilson
from mix13 import FOLDS, Data, prototypes, scores, summary
from recipes13 import FAMILY, records
from sources13 import NAMES, group

from skullbench.common import digest, write
from skullbench.features import INPUTS

CHOICE = dict(inputs=("rgb",), style="real", balance=True, borrow=False)
CC = ("by", "cc0", "0")


def open_rights(r):
    """Any Creative Commons licence or public domain, noncommercial included."""
    return str(r.get("rights", "")).startswith(CC)


def halves(data):
    """Pick a setting on half of the folds and score it on the other half, both ways."""
    out = []
    names = dict(rgb=("rgb",), black=("black",), both=INPUTS)
    grid = list(product(names, ("none", "synthetic", "real"), ((0, 0), (1, 0), (1, 1))))
    guesses = {
        (n, s, b): scores(data, names[n], s, bool(b[0]), bool(b[1])).argmax(1) for n, s, b in grid
    }
    for half in (0, 1):
        pick = (data.folds >= 0) & (data.folds % 2 == half)
        test = (data.folds >= 0) & (data.folds % 2 != half)
        best = max(grid, key=lambda g: summary(data, guesses[g], pick)[0]["species"])
        out.append((best, summary(data, guesses[best], test)[0]))
    return out


def inside(data):
    """Naturalis skulls left out in ten folds while every outside skull stays in."""
    fold = np.array([int(digest("E013:" + r["key"]), 16) % FOLDS for r in data.rows])
    fold[data.n :] = -1
    guess = np.zeros(data.n, dtype=int)
    for f in range(FOLDS):
        move, centres = prototypes(data, "rgb", fold != f, "real", True, False)
        mine = np.flatnonzero(fold == f)
        guess[mine] = (move(data.x["rgb"][mine]) @ centres.T).argmax(1)
    return guess


if __name__ == "__main__":
    bank, others = records()
    data = Data(bank, others)
    names, outside = np.array(data.names), data.folds >= 0
    table = []

    def report(part, guess, keep):
        for k in data.names:
            mine = np.flatnonzero(keep & (data.labels == k))
            if len(mine):
                got = names[guess[mine]]
                hits = int((got == k).sum())
                low, high = wilson(hits, len(mine))
                family = sum(FAMILY[g] == FAMILY[k] for g in got)
                row = dict(part=part, truth=k, n=len(mine), species=hits, family=family)
                table.append(row | dict(low=low, high=high))
        mine = [r for r in table if r["part"] == part]
        n, hits, family = (sum(r[c] for r in mine) for c in ("n", "species", "family"))
        macro = mean(r["species"] / r["n"] for r in mine)
        print(f"{part:32} n {n:3} species {hits:3} macro {macro:.3f} family {family:3}", flush=True)

    base = scores(data, **CHOICE).argmax(1)
    where = np.array(["Naturalis"] * data.n + [group(r) for r in others])
    is_fresh = np.array([r.get("quality") is not None and r["key"][:2] == "13" for r in data.rows])
    fact = lambda f: np.array([bool(f(r)) for r in data.rows])  # noqa: E731
    report("all outside", base, outside)
    report("fresh skulls", base, is_fresh)
    report("fresh clear", base, is_fresh & fact(lambda r: r.get("quality") == "clear"))
    report("fresh hard", base, is_fresh & fact(lambda r: r.get("quality") == "hard"))
    report("fresh research grade", base, is_fresh & fact(lambda r: r.get("grade") == "research"))
    late = fact(lambda r: r.get("kind") == "field" and r.get("created", "") >= SNAPSHOT)
    report("finds after snapshot", base, late)
    for name in NAMES:
        report(f"{name}, source in", base, where == name)
        allow = outside & (where != name)
        report(f"{name}, source out", scores(data, **CHOICE, allow=allow).argmax(1), where == name)
    world = outside & (data.worlds != "finds")
    report("all finds, all finds out", scores(data, **CHOICE, allow=world).argmax(1), data.worlds == "finds")
    report("all finds, all finds in", base, data.worlds == "finds")
    licensed = fact(open_rights)
    print("licensed references", int((licensed & outside).sum()), "of", int(outside.sum()))
    report("only licensed references", scores(data, **CHOICE, allow=licensed).argmax(1), outside)
    report("Naturalis, left out", np.r_[inside(data), base[data.n :]], ~outside)
    for best, result in halves(data):
        print("picked on half", best, {k: round(v, 3) for k, v in result.items()})
    write(RESULTS / "stress.csv", table)
    rows = []
    for i in np.flatnonzero(outside):
        r = data.rows[i]
        row = dict(key=r["key"], kind=r["kind"], source=group(r), quality=r.get("quality", ""))
        rows.append(row | dict(truth=r["label"], guess=str(names[base[i]])))
    write(RESULTS / "chosen-predictions.csv", rows)
