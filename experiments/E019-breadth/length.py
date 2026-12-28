"""Does a skull length still help when people measure it the way they really do?

People wrote the length of 175 skulls beside their record (results/E019/told-lengths.csv). How far each lies from the typical length of its species holds everything that goes
wrong, from young animals to broken snouts and wrong rulers. Every development find gets such an error by lot and is named with and without it. The same is done with made-up errors,
as in the audit. The likelihood is fitted on one half of the people and the errors are drawn from the other half, then the other way round.

Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/length.py
"""

import csv
import math
from itertools import product

import numpy as np
from place import OUT, Places, halves, loaded, report, surprise

PLACE = dict(
    width=75, trust=10, power=0.5, floor=0.03, farm=0.03, found=0
)  # chosen by place.py on the first half of the finders, list of 101
ERROR = dict(exact=0.03, rough=0.15)
FLAT = 1 / math.log(200)  # any length from 5 mm to 1 m


def table():
    return {
        r["species"]: (math.log(float(r["typical_mm"])), float(r["spread"]))
        for r in csv.DictReader(open(OUT / "lengths.csv"))
    }


def told():
    typical = table()
    rows = [r for r in csv.DictReader(open(OUT / "told-lengths.csv")) if r["off"]]
    return (
        np.array([float(r["off"]) for r in rows]),
        np.array([r["how"] for r in rows]),
        np.array([typical[r["species"]][1] for r in rows]),
        np.array([int(r["broken"]) for r in rows]),
    )


def bell(x, wide):
    return np.exp(-((x / wide) ** 2) / 2) / (wide * math.sqrt(2 * math.pi))


def likelihood(x, wide, odd, broken, short, loose):
    """How well a length fits. Whole skulls lie around the typical length, broken and young ones below it, and a few are plain wrong."""
    return (
        odd * FLAT
        + broken * bell(x + short, np.hypot(wide, loose))
        + (1 - odd - broken) * bell(x, wide)
    )


def fitted(off, how, spread):
    wide = np.hypot(spread, np.array([ERROR[h] for h in how]))
    grid = product(
        (0.03, 0.05, 0.08, 0.12),
        (0, 0.1, 0.15, 0.2, 0.3),
        (0.15, 0.25, 0.35),
        (0.15, 0.25, 0.35),
    )
    return max(grid, key=lambda p: np.log(likelihood(off, wide, *p)).sum())


def main():
    off, how, spread, _ = told()
    rng = np.random.default_rng(7)
    half = rng.permutation(len(off)) % 2 == 0
    fits = {
        side: fitted(off[half == side], how[half == side], spread[half == side])
        for side in (True, False)
    }
    print("odd, broken, short, loose:", fits, "all", fitted(off, how, spread))
    b, seen = loaded()
    typical, rows = table(), []
    for least in (10**9, 30, 1):
        d = Places(b, [k for k in b.listed(least) if k in typical], seen)
        centre, own = (np.array([typical[k][i] for k in d.k]) for i in (0, 1))
        some = d.use & ~halves(d, 19)
        where = {"none": np.zeros(d.s.shape), "place": d.factor("both", **PLACE)}
        for place, term in where.items():
            base = d.s + term
            rows.append(
                dict(
                    names=len(d.k),
                    place=place,
                    length="none",
                    errors="",
                    rule="",
                    **report(d, base, some),
                    surprise=round(surprise(base[some], d.target[some]), 3),
                )
            )
            for kind in ("exact", "rough"):
                wide = np.hypot(own, ERROR[kind])
                for errors, rule in (
                    ("made up", "as before"),
                    ("real", "as before"),
                    ("real", "with broken skulls"),
                ):
                    tries = []
                    for n in range(10):
                        side = (
                            n % 2 == 0
                        )  # errors of one half of the people, the likelihood of the other
                        if errors == "real":
                            x = rng.choice(off[(half == side) & (how == kind)], len(d.s))
                        else:
                            x = rng.normal(0, own[d.target]) + rng.normal(
                                0, ERROR[kind], len(d.s)
                            )
                        gap = (centre[d.target] + x)[:, None] - centre
                        p = (
                            likelihood(gap, wide, 0.05, 0, 0.25, 0.25)
                            if rule == "as before"
                            else likelihood(gap, wide, *fits[not side])
                        )
                        y = base + np.log(p)
                        tries.append(
                            report(d, y, some)
                            | dict(surprise=surprise(y[some], d.target[some]))
                        )
                    mean = {
                        k: round(
                            float(np.mean([t[k] for t in tries if t[k] != ""] or [np.nan])),
                            3 if k == "surprise" else 1,
                        )
                        for k in tries[0]
                    }
                    rows.append(
                        dict(names=len(d.k), place=place, length=kind, errors=errors, rule=rule)
                        | mean
                    )
    with open(OUT / "length.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(*r.values())


if __name__ == "__main__":
    main()
