"""Species when sure, else genus or family. Limits come from the first half of the finders and are tried on the other half.

Strangers are finds of species that the list does not hold. There the best answer is the right genus or family, or none.
The limits are set with the place alone and then tried with only the country known and with a length as well, wrong as people measure.
Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/careful.py
"""

import csv
import json

import numpy as np
from length import ERROR, OUT, PLACE, likelihood, table, told
from place import Places, halves, loaded

from skullid.place import Places as Shipped

WANTED = 0.9
MIX = (
    0.03,
    0.2,
    0.25,
    0.35,
)  # odd, broken, short, loose, fitted by length.py on all who wrote a length


def world():
    return {r["name"]: r for r in csv.DictReader(open("src/skullid/world.csv"))}


def limit(sure, right, wanted=WANTED, fewest=20):
    """The lowest share at which everything above it is right as often as wanted."""
    order = np.argsort(-sure)
    good = np.cumsum(right[order]) / np.arange(1, len(order) + 1)
    here = np.flatnonzero(good >= wanted)
    here = here[here >= fewest - 1]
    return float(sure[order][here[-1]]) if len(here) else 1.01


def levels(x, groups):
    """Best name and its share at each level, for every find."""
    p = np.exp(x - x.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    out = []
    for g in groups:
        u, at = np.unique(g, return_inverse=True)
        q = np.zeros((len(p), len(u)))
        np.add.at(q.T, at, p.T)
        out.append((u[q.argmax(1)], q.max(1)))
    return out


def by_country(d, names):
    """The factor when only the country is known, from the table that ships, for finds in a country that a bone record names."""
    shipped = Shipped()
    votes = {}
    from place import HOME, cell

    for line in open(HOME / "bones.jsonl"):
        r = json.loads(line)
        if r["decimalLatitude"] is not None and r["countryCode"]:
            at = tuple(int(v) for v in cell(r["decimalLatitude"], r["decimalLongitude"]))
            votes.setdefault(at, []).append(r["countryCode"])
    term, some = np.zeros(d.s.shape), np.zeros(len(d.s), bool)
    known = {}
    for i, (y, x) in enumerate(zip(*cell(d.lat, d.lon), strict=True)):
        here = votes.get((int(y), int(x)))
        code = max(set(here), key=here.count).casefold() if here else None
        if code in shipped.areas:
            if code not in known:
                likely = shipped.find(code).likely
                known[code] = np.log([likely[k] for k in names])
            term[i], some[i] = known[code], True
    return term, some


def main():
    b, seen = loaded()
    names, typical = world(), table()
    rows, rng = [], np.random.default_rng(11)
    d = Places(b, [k for k in b.listed(1) if k in names], seen)

    def of(ks):
        return [
            np.array([names[k]["species"] if k in names else k for k in ks]),
            np.array([(names[k]["species"] if k in names else k).split()[0] for k in ks]),
            np.array([names[k]["family"] if k in names else k for k in ks]),
        ]  # noqa: E731

    groups, truth = of(d.k), of(d.truth)
    first = halves(d, 19)
    place = d.factor("both", **PLACE)
    off, how, _, _ = told()
    centre, own = (
        np.array([typical[k][i] if k in typical else np.nan for k in d.k]) for i in (0, 1)
    )
    true = np.array([typical.get(k, (np.nan, 0))[0] for k in d.truth])

    def length(kind):
        gap = (true + rng.choice(off[how == kind], len(true)))[:, None] - centre
        p = likelihood(gap, np.hypot(own, ERROR[kind]), *MIX)
        return np.log(np.where(np.isfinite(p), p, np.nanmedian(p, 1, keepdims=True)))

    country, there = by_country(d, groups[0])
    everybody = np.ones(len(d.s), bool)
    arms = {
        "exact place": (place, everybody),
        "country": (country, there),
        "place and ruler": (place + length("exact"), np.isfinite(true)),
        "place and guess": (place + length("rough"), np.isfinite(true)),
    }
    limits = None
    for title, (term, known) in arms.items():
        found = levels(d.s + term, groups)
        right = [name == t for (name, _), t in zip(found, truth, strict=True)]
        if limits is None:
            some, limits = d.finds & first, []
            for (_, sure), ok in zip(found, right, strict=True):
                limits.append(round(limit(sure[some], ok[some]), 3))
                some = some & (sure < limits[-1])
            print("limits", limits)
        said = np.select(
            [sure >= v for (_, sure), v in zip(found, limits, strict=True)], [0, 1, 2], 3
        )
        for part, test in (
            ("all finds", d.finds),
            ("northern names", d.use & d.old),
            ("other names", d.use & ~d.old),
            ("strangers", d.finds & ~d.use),
        ):
            test = test & ~first & known
            row, good = (
                dict(
                    names=len(d.k),
                    knows=title,
                    finds_of=part,
                    finds=int(test.sum()),
                    best_name_right=round(100 * float(right[0][test].mean()), 1),
                ),
                0,
            )
            for i, level in enumerate(("species", "genus", "family")):
                here = test & (said == i)
                good += int(right[i][here].sum())
                row |= {
                    f"says_{level}": round(100 * here.sum() / test.sum(), 1),
                    f"{level}_right": round(100 * float(right[i][here].mean()), 1)
                    if here.any()
                    else "",
                }
            spoken = int((test & (said < 3)).sum())
            row |= dict(
                silent=round(100 * float((said[test] == 3).mean()), 1),
                right_when_it_speaks=round(100 * good / max(spoken, 1), 1),
            )
            rows.append(row)
            print(*row.values(), flush=True)
    with open(OUT / "careful.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
