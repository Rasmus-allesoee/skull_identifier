"""Skull length on top of the chosen image recipe, exact, rough, wrong or missing.

Size differs between regions, so species means from Naturalis get an extra spread. It is the
typical shift of species means in the measured museums other than the one being tested.
"""

from collections import defaultdict
from statistics import mean

import numpy as np
from fuse13 import WAYS, recall
from inputs13 import RESULTS
from mix13 import FOLDS, Data, prototypes, scores
from recipes13 import records
from sources13 import group
from stress13 import CHOICE

from skullbench.common import digest, rows, write
from skullid.evidence import fit_lengths, fit_sharpness


def regional(measured, size, model, leave):
    """Root mean square shift of species means in other museums, on the log scale."""
    cells = defaultdict(list)
    for r in measured:
        if group(r) != leave:
            cells[r["source"], r["label"]].append(np.log(size[r["key"]]))
    shifts = [np.mean(v) - model["centres"][k] for (_, k), v in cells.items()]
    return float(np.sqrt(np.mean(np.square(shifts))))


if __name__ == "__main__":
    bank, others = records()
    data = Data(bank, others)
    size = {r["key"]: float(r["length_mm"]) for r in rows(RESULTS / "lengths.csv")}
    outside = data.folds >= 0
    named = lambda s: dict(zip(data.names, map(float, s), strict=True))  # noqa: E731
    base = scores(data, **CHOICE)
    sharp = {
        f: fit_sharpness(
            [named(base[i]) for i in np.flatnonzero(outside & (data.folds != f))],
            [data.labels[i] for i in np.flatnonzero(outside & (data.folds != f))],
        )
        for f in range(FOLDS)
    }
    print("sharpness", sharp)
    whole = fit_lengths([size[r["key"]] for r in bank], [r["label"] for r in bank])
    measured = [r for r in others if r["key"] in size]
    wide = {g: regional(measured, size, whole, g) for g in {group(r) for r in measured} | {None}}
    print("regional spread", {k: round(v, 3) for k, v in wide.items()})
    index = {r["key"]: i for i, r in enumerate(data.rows)}
    table = []

    def add(where, items):
        cells = defaultdict(list)
        for label, cases in items:
            for way in WAYS:
                got = [recall(*case, way, label) for case in cases]
                cells[label, way].append(tuple(mean(x) for x in zip(*got, strict=True)))
        for label in sorted({k for k, _ in cells}):
            line = []
            for way in WAYS:
                v = cells[label, way]
                row = dict(where=where, truth=label, length=way, n=len(v))
                row |= dict(species=sum(a for a, _ in v), family=sum(b for _, b in v))
                table.append(row)
                line.append(f"{way} {row['species']:.1f}/{row['family']:.1f}")
            print(f"{where:28}{label:26}{len(v):4}", *line, flush=True)

    fold = np.array([int(digest("E013:" + r["key"]), 16) % FOLDS for r in bank])
    inner = np.zeros((data.n, len(data.names)))
    for f in range(FOLDS):
        train = np.r_[fold != f, np.ones(len(others), dtype=bool)]
        move, centres = prototypes(data, "rgb", train, "real", True, False)
        mine = np.flatnonzero(fold == f)
        inner[mine] = move(data.x["rgb"][mine]) @ centres.T
    inside = []
    for i, r in enumerate(bank):
        rest = [x for x in bank if x["key"] != r["key"]]
        model = fit_lengths([size[x["key"]] for x in rest], [x["label"] for x in rest])
        model["regional"] = wide[None]
        inside.append((r["label"], [(named(inner[i]), sharp[0], model, size[r["key"]])]))
    add("Naturalis, left out", inside)

    def museums(score):
        for r in measured:
            i, model = index[r["key"]], whole | dict(regional=wide[group(r)])
            yield r["label"], [(named(score[i]), sharp[data.folds[i]], model, size[r["key"]])]

    add("museums, source in", museums(base))
    alone = base.copy()
    for name in {group(r) for r in measured}:
        mine = np.array([False] * data.n + [group(r) == name for r in others])
        alone[mine] = scores(data, **CHOICE, allow=outside & ~mine)[mine]
    add("museums, source out", museums(alone))
    drawn = defaultdict(list)
    for r in bank:
        for sign in (-1, 1):
            drawn[r["label"]].append(size[r["key"]] * float(np.exp(sign * wide[None])))

    def finds(score):
        model = whole | dict(regional=wide[None])
        for i in np.flatnonzero(data.worlds == "finds"):
            case = [(named(score[i]), sharp[data.folds[i]], model, mm) for mm in drawn[data.labels[i]]]
            yield data.labels[i], case

    add("finds, simulated length", finds(base))
    foreign = scores(data, **CHOICE, allow=outside & (data.worlds != "finds"))
    add("finds, no finds as references", finds(foreign))
    for where in dict.fromkeys(r["where"] for r in table):
        for way in WAYS:
            mine = [r for r in table if (r["where"], r["length"]) == (where, way)]
            print(f"{where:30}{way:9}", *(f"{sum(r[c] for r in mine):.1f}" for c in ("n", "species", "family")))
    write(RESULTS / "length-chosen.csv", table)
