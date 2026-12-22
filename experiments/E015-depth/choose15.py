"""Everything the freeze needs beyond the main table, on development skulls only.

choose15.py layers | strangers | length [--write]. Folds must exist, see mix15.py. layers compares
the trained layer before and after style suppression, averaged with the species averages, and with
its strength chosen without the tested finders. strangers compares ways to refuse. length repeats
E014's test on measured museum skulls.
"""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from build15 import lengths as with_other
from mix15 import (
    ENOUGH,
    LISTED,
    OLD,
    RESULTS,
    SHARP,
    by_average,
    by_layer,
    cached,
    everything,
    gather,
    rehearse,
)

from skullbench import north
from skullbench.common import digest, write
from skullbench.north import FOLDS, macro, tally
from skullid import layer
from skullid.evidence import OTHER

AMOUNT = 0.0003  # the strength every training fold chose
AMOUNTS = (None, 0.001, 0.0003, 0.0001)
MANY = 30  # finds from which a species counts as well covered


def unstyled(data, part, f):
    """The same fold on raw vectors, so that only the layer may suppress style."""
    mine = data.folds != f
    centre = data.x[mine].mean(0)
    flat = lambda a: ((a - centre) / np.linalg.norm(a - centre, axis=1, keepdims=True)).astype(np.float32)  # noqa: E731
    z, names = flat(data.x[mine]), part["fitted"]["names"]
    weight = layer.balanced(part["labels"], part["worlds"])[:, None]
    mean = np.array([(weight * z)[part["labels"] == k].sum(0) for k in names])
    mean /= np.linalg.norm(mean, axis=1, keepdims=True)
    fresh = dict(z=z, fitted=dict(names=names, directions=mean))
    fresh |= dict(new=flat(data.x[data.folds == f]), other=flat(data.stranger_x[part["strange"]]))
    return part | fresh


def held(data, parts, amount):
    """Out-of-fold scores of every find, one column per listed species."""
    scored = [by_average(p) if amount is None else by_layer(p, amount) for p in parts]
    return gather(data, parts, scored)


def line(rows, scores):
    hit, kin, _ = tally(rows, LISTED[scores.argmax(1)])
    some = lambda low, high: macro({k: v for k, v in hit.items() if low <= len(v) < high}, 1)  # noqa: E731
    row = dict(species=macro(hit, ENOUGH), family=macro(kin, ENOUGH))
    row |= dict(old=float(np.mean([np.mean(hit[k]) for k in OLD])), skulls=sum(map(sum, hit.values())))
    return row | dict(many_finds=some(MANY, 10**6), few_finds=some(ENOUGH, MANY))


def layers(data):
    finds = np.flatnonzero(data.worlds == "finds")
    rows, folds = [data.rows[i] for i in finds], data.folds[finds]
    parts = cached(False)
    plain = {a: held(data, parts, a)[0][finds] for a in AMOUNTS}
    parts = [unstyled(data, p, f) for f, p in enumerate(parts)]
    raw = {a: held(data, parts, a)[0][finds] for a in AMOUNTS}
    table = [dict(vectors="style suppressed", layer=str(a), **line(rows, s)) for a, s in plain.items()]
    table += [dict(vectors="raw", layer=str(a), **line(rows, s)) for a, s in raw.items()]
    for a in AMOUNTS[1:]:
        both = (plain[None] + plain[a]) / 2
        table.append(dict(vectors="mean of both", layer=str(a), **line(rows, both)))
    nested = np.zeros_like(plain[None])
    for f in range(FOLDS):
        seen = np.flatnonzero(folds != f)
        inner = {a: line([rows[i] for i in seen], s[seen])["species"] for a, s in plain.items()}
        best = max(inner, key=inner.get)
        nested[folds == f] = plain[best][folds == f]
        print("fold", f, "chooses", best)
    table.append(dict(vectors="style suppressed", layer="chosen inside", **line(rows, nested)))
    detail = []
    for name, s in (("averages", plain[None]), ("layer", plain[AMOUNT])):
        hit, kin, false = tally(rows, LISTED[s.argmax(1)])
        for k in sorted(hit):
            row = dict(setting=name, species=k, finds=len(hit[k]), hits=sum(hit[k]))
            detail.append(row | dict(family_hits=sum(kin[k]), false_alarms=false[k]))
    sharp = {a: north.sharpness(plain[a], list(data.labels[finds])) for a in (None, AMOUNT)}
    share = north.shares(rows)
    print("sharpness", sharp, "threshold", {a: north.threshold(plain[a].max(1), share) for a in sharp})
    for a in sharp:
        p = north.posterior(plain[a], SHARP)
        right = LISTED[p.argmax(1)] == data.labels[finds]
        for low, high in ((0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)):
            mine = (p.max(1) >= low) & (p.max(1) < high)
            print(a, f"stated {p.max(1)[mine].mean():.2f} right {right[mine].mean():.2f} of {mine.sum()}")
    return dict(layers=table, development=detail)


def even(flags, labels):
    return float(np.mean([flags[labels == k].mean() for k in np.unique(labels)]))


def limit(values, labels, share):
    """The lowest limit above which at most this share of listed finds lies, species equal."""
    best = np.inf
    for v in np.sort(values)[::-1]:
        if even(values >= v, labels) > share:
            break
        best = v
    return best


def strangers(data):
    finds = np.flatnonzero(data.worlds == "finds")
    known, table = data.labels[finds], []
    for a in (None, AMOUNT):
        signals = {}
        for teach in (False, True):
            inside, beyond, met = held(data, cached(teach), a)
            top = inside[finds].max(1)
            far = np.array([r["scores"].max() for r in met])
            if teach:
                away = np.array([r["beyond"] for r in met])
                signals["another mammal"] = beyond[finds] - top, away - far
            else:
                signals["low similarity"] = -top, -far
        labels = np.array([r["label"] for r in met])
        taught = np.array([r["taught"] for r in met])
        for name, (mine, other) in signals.items():
            for share in (0.05, 0.1, 0.2):
                cut = limit(mine, known, share)
                row = dict(layer=str(a), signal=name, allowed=share, limit=float(cut))
                row |= dict(turned_away=even(mine >= cut, known))
                row |= dict(taught_caught=even((other >= cut)[taught], labels[taught]))
                row |= dict(unknown_caught=even((other >= cut)[~taught], labels[~taught]))
                table.append(row)
    return dict(refusal=table)


def length(data):
    from gain14 import OTHERS, SMALL, answers, size_of  # the same test as in E014

    size = size_of()
    known = [i for i, r in enumerate(data.rows) if r["key"] in size]
    tested = [i for i in known if data.labels[i] in SMALL + OTHERS]
    # Naturalis skulls are never tested otherwise, so they get folds of their own here.
    for i in tested:
        if data.folds[i] < 0:
            data.folds[i] = int(digest("E014:" + data.rows[i]["key"]), 16) % FOLDS
    parts = [rehearse(data, f, teach=False) for f in range(FOLDS)]
    table = []
    for name, a in (("averages", None), ("layer", AMOUNT)):
        inside = held(data, parts, a)[0]
        for i in tested:
            model = with_other(data, without=data.rows[i]["key"])
            model["centres"].pop(OTHER)
            for how, got in answers(inside[i], LISTED, SHARP, model, size[data.rows[i]["key"]]):
                truth = data.labels[i]
                row = dict(setting=name, key=data.rows[i]["key"], world=data.worlds[i], truth=truth)
                table.append(row | dict(length=how, species=float(np.mean([g == truth for g in got]))))
        total = defaultdict(float)
        for r in (r for r in table if r["setting"] == name):
            total[r["truth"] in SMALL, r["length"]] += r["species"]
            total[r["truth"] in SMALL, "n"] += r["length"] == "none"
        print(name, "small mustelids", {k[1]: round(v, 1) for k, v in total.items() if k[0]})
        print(name, "others", {k[1]: round(v, 1) for k, v in total.items() if not k[0]})
    return {"length-gain": table}


if __name__ == "__main__":
    found = dict(layers=layers, strangers=strangers, length=length)[sys.argv[1]](everything())
    for name, table in found.items():
        for r in table if len(table) < 80 else ():
            print({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
        if "--write" in sys.argv:
            write(Path(RESULTS) / f"{name}.csv", table)
