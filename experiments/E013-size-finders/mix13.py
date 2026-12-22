"""Mixed references with observers held out: inputs, balancing, real style, uncovered species.

Ten folds by observer or museum skull. Everything fitted sees neither the tested skull nor
any other by its observer.
"""

import sys
from collections import defaultdict
from statistics import mean

import numpy as np
from inputs13 import RESULTS, SPECIES
from recipes13 import FAMILY, FOX, records
from sources13 import owner

from skullbench.common import digest, write
from skullbench.features import BANK, CONFIRM, FRESH, INPUTS, PANEL, vectors
from skullbench.style import choose, stacks
from skullid import whiten
from skullid.whiten import unit

FOLDS = 10


def fold(r):
    return int(digest("E013:" + str(owner(r))), 16) % FOLDS


def broad(r):
    """Three photographic worlds: Naturalis, other museums and finds."""
    if r.get("set") is None:
        return "naturalis"
    return "finds" if r["kind"] == "field" else "museums"


class Data:
    def __init__(self, bank, others, encoder="bioclip2"):
        self.rows = bank + others
        self.n = len(bank)
        self.labels = np.array([r["label"] for r in self.rows])
        self.worlds = np.array([broad(r) for r in self.rows])
        self.folds = np.array([-1] * self.n + [fold(r) for r in others])
        self.names = sorted(set(self.labels))
        sources = [vectors(encoder, s) for s in (BANK, PANEL, CONFIRM, FRESH)]
        found = {k: v for s in sources for k, v in s.items()}
        self.x = {m: unit(np.array([found[r["key"]][m] for r in self.rows])) for m in INPUTS}
        self.views = stacks(encoder, bank)
        inside = self.labels[: self.n]
        self.amount = {m: choose(bank, self.views[m], inside)[0] for m in INPUTS}
        self.cache = {}


def scatter(data, m, train, real):
    """Within-species scatter: renderings plus differences between skulls of one species."""
    kept = train[: data.n]
    views, inside = data.views[m][kept], data.labels[: data.n][kept]
    skulls = unit(views.mean(1))
    style = (views - views.mean(1, keepdims=True)).reshape(-1, views.shape[-1])
    total = style.T @ style / (len(style) - len(skulls))
    centre = np.stack([skulls[inside == k].mean(0) for k in data.names])
    if not real:
        spread = views.mean(1) - np.stack([views.mean(1)[inside == k].mean(0) for k in inside])
        return total + spread.T @ spread / (len(skulls) - len(data.names)), centre.mean(0)
    parts = []
    for k in data.names:
        mine = [skulls[inside == k], data.x[m][data.n :][(train & (data.labels == k))[data.n :]]]
        both = np.concatenate(mine)
        # Each world counts equally, so 80 fox finds do not define what style is.
        weight = np.concatenate([np.full(len(p), 1 / max(len(p), 1)) for p in mine])
        weight /= weight.sum()
        middle = weight @ both
        gap = (both - middle) * np.sqrt(weight)[:, None]
        parts.append(gap.T @ gap * len(both) / max(len(both) - 1, 1))
    return total + np.mean(parts, 0), centre.mean(0)


def transform(data, m, train, style):
    """Centre and matrix that suppress style, or None for plain cosine."""
    if style == "none":
        return None
    seen = train if style == "real" else train[: data.n]
    name = (m, style, seen.tobytes())
    if name in data.cache:
        return data.cache[name]
    total, centre = scatter(data, m, train, style == "real")
    size, amount = len(total), data.amount[m]
    total = (1 - amount) * total + amount * np.trace(total) / size * np.eye(size)
    values, axes = np.linalg.eigh(total)
    data.cache[name] = centre, (axes / np.sqrt(values)) @ axes.T
    return data.cache[name]


def prototypes(data, m, train, style, balance, borrow):
    """Species directions from Naturalis plus the training skulls outside it."""
    model = transform(data, m, train, style)
    move = (lambda a: a) if model is None else (lambda a: whiten.apply(model, a))
    if model is None:
        inside = data.x[m][: data.n]
    else:
        shape = data.views[m].shape
        inside = move(data.views[m].reshape(-1, shape[-1])).reshape(shape).mean(1)
    x = move(data.x[m])
    x[: data.n] = inside
    cell = lambda k, w: train & (data.labels == k) & (data.worlds == w)  # noqa: E731
    shift = {}
    for w in ("museums", "finds"):
        both = [k for k in data.names if cell(k, w).sum() >= 3]
        if both:
            gaps = [x[cell(k, w)].mean(0) - x[cell(k, "naturalis")].mean(0) for k in both]
            shift[w] = np.mean(gaps, 0)
    out = []
    for k in data.names:
        means = {w: x[cell(k, w)].mean(0) for w in ("naturalis", "museums", "finds") if cell(k, w).any()}
        if borrow:
            for w in shift:
                means.setdefault(w, means["naturalis"] + shift[w])
        pooled = x[train & (data.labels == k)].mean(0)
        out.append(np.mean(list(means.values()), 0) if balance or borrow else pooled)
    return move, unit(np.stack(out))


def scores(data, inputs, style, balance, borrow, drop=None, allow=None):
    """Similarities for every outside skull, with its fold left out of all fitting.

    drop removes one species' outside references. allow limits which outside skulls may
    serve as references at all.
    """
    out = np.zeros((len(data.rows), len(data.names)))
    for f in range(FOLDS):
        test = data.folds == f
        if drop is not None:
            test &= data.labels == drop
        if not test.any():
            continue
        train = data.folds != f
        if drop is not None:
            train &= (data.labels != drop) | (data.folds < 0)
        if allow is not None:
            train &= allow | (data.folds < 0)
        for m in inputs:
            move, centres = prototypes(data, m, train, style, balance, borrow)
            out[test] += move(data.x[m][test]) @ centres.T / len(inputs)
    return out


def summary(data, guess, tested):
    """Mean recall over species with five or more outside skulls, families and false foxes."""
    hit, family = defaultdict(list), defaultdict(list)
    fresh, false = defaultdict(list), 0
    for i in np.flatnonzero(tested):
        r, g = data.rows[i], data.names[guess[i]]
        hit[r["label"]].append(g == r["label"])
        family[r["label"]].append(FAMILY[g] == FAMILY[r["label"]])
        if r["set"] == FRESH:
            false += g == FOX != r["label"]
            if r["kind"] == "field" or r["label"] == "Mustela nivalis":
                fresh[r["label"]].append(g == r["label"])
    big = [k for k, v in hit.items() if len(v) >= 5]
    five = mean(mean(fresh[k]) for k in SPECIES) if set(SPECIES) <= set(fresh) else float("nan")
    return dict(
        species=mean(mean(hit[k]) for k in big),
        family=mean(mean(family[k]) for k in big),
        fresh_five=five,
        false_fox=int(false),
    ), hit


if __name__ == "__main__":
    bank, others = records()
    data = Data(bank, others)
    print("shrinkage", data.amount)
    outside = data.folds >= 0
    table = []
    grid = [
        (name, style, balance, borrow)
        for name in ("rgb", "black", "both")
        for style in ("none", "synthetic", "real")
        for balance, borrow in ((False, False), (True, False), (True, True))
    ]
    only = sys.argv[1:]
    for name, style, balance, borrow in grid:
        if only and name not in only:
            continue
        inputs = INPUTS if name == "both" else (name,)
        guess = scores(data, inputs, style, balance, borrow).argmax(1)
        result, hit = summary(data, guess, outside)
        gone = []
        for k in ("Vulpes vulpes", "Martes foina", "Martes martes", "Sciurus vulgaris", "Mustela nivalis"):
            mine = outside & (data.labels == k)
            g = scores(data, inputs, style, balance, borrow, drop=k).argmax(1)
            gone.append(float((np.array(data.names)[g[mine]] == k).mean()))
        row = dict(input=name, style=style, balanced=balance, borrowed=borrow) | result
        row |= dict(uncovered=mean(gone)) | {k: int(sum(v)) for k, v in sorted(hit.items())}
        table.append(row)
        print(*(f"{v:.3f}" if isinstance(v, float) else str(v)[:9] for v in row.values()), [round(g, 2) for g in gone], flush=True)
    print({k: len(v) for k, v in sorted(hit.items())})
    if not only:
        write(RESULTS / "mixtures.csv", table)
