"""Is the gain from the place real, and what does it cost? Uses the setting that place.py chose on half of the finders.

leak      maps of records up to 2017 against finds uploaded from 2018 on, beside today's maps on the same finds
country   only the country of the find is known, so its squares are averaged
imported  every find gets the place of a random find on another continent
lists     how many names the list can hold, with and without the place

Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/checks.py leak|country|imported|lists
"""

import csv
import json
import sys

import numpy as np
import place
from place import (
    BEND,
    HOME,
    OUT,
    Places,
    cell,
    grid,
    halves,
    kernels,
    loaded,
    report,
    smooth,
    surprise,
)

# Chosen on the first half of the finders for the list of 101 names, see results/E019/place.csv.
CHOSEN = dict(bend="bent", width=75, power=0.75, floor=0.01, farm=0.01, found=0.25)
HEAT = 1.0


def written(name, rows):
    with open(OUT / f"place-{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(*r.values())


def told(d, term, some, **about):
    x = d.s * HEAT + term
    return (
        about | report(d, x, some) | dict(surprise=round(surprise(x[some], d.target[some]), 3))
    )


def created():
    out = {}
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        out[str(r["record"])] = int(r["created"][:4])
    return out


def leak():
    b, seen = loaded()
    names = [str(k) for k in seen["names"]]
    old = np.stack(
        [
            np.zeros((place.ROWS, place.COLUMNS), np.float32)
            if not (HOME / "grids-2017" / f"{k}.npz").exists()
            else place.grid(k, "grids-2017")
            for k in names
        ]
    )
    place.apart(old, {k: i for i, k in enumerate(names)})
    y, x = cell(seen["lat"], seen["lon"])
    before = dict(seen) | {
        "bent-75": smooth(BEND["bent"](old), 75)[:, y, x].T,
        "total-bent": BEND["bent"](old).sum((1, 2)),
    }
    year = created()
    record = place.records(b)
    late = np.array([year.get(record[b.files[i]], 0) >= 2018 for i in seen["rows"]])
    rows = []
    for least in (10**9, 30, 10):
        listed = b.listed(least)
        for title, s in (("none", None), ("today", seen), ("up to 2017", before)):
            d = Places(b, listed, s or seen)
            term = d.factor("common", **CHOSEN) if s else np.zeros(d.s.shape)
            rows.append(told(d, term, d.use & late, names=len(d.k), maps=title))
    written("leak", rows)


def country():
    """The factor of a whole country is the middle of its squares, each counted by how many mammals people recorded there."""
    b, seen = loaded()
    names = [str(k) for k in seen["names"]]
    maps = np.stack(
        [
            grid(k)
            if (HOME / "grids" / f"{k}.npz").exists()
            else np.zeros((place.ROWS, place.COLUMNS), np.float32)
            for k in names
        ]
    )
    place.apart(maps, {k: i for i, k in enumerate(names)})
    bent = BEND["bent"](maps)
    # The country of a square is that of most bone records in it.
    votes = {}
    for line in open(HOME / "bones.jsonl"):
        r = json.loads(line)
        if r["decimalLatitude"] is not None and r["countryCode"]:
            at = tuple(int(v) for v in cell(r["decimalLatitude"], r["decimalLongitude"]))
            votes.setdefault(at, {}).setdefault(r["countryCode"], 0)
            votes[at][r["countryCode"]] += 1
    owner = {at: max(v, key=v.get) for at, v in votes.items()}
    total = {}
    for at, c in owner.items():
        total[c] = total.get(c, 0) + bent[:, at[0], at[1]]
    y, x = cell(seen["lat"], seen["lon"])
    where = [owner.get((int(a), int(o))) for a, o in zip(y, x, strict=True)]
    flat = np.stack([total[c] if c else np.ones(len(names)) for c in where]).astype(np.float32)
    wide = dict(seen) | {"bent-75": flat}
    has = np.array([c is not None for c in where])
    big = np.isin(
        np.array([c or "" for c in where]),
        ["US", "CA", "AU", "RU", "BR", "CN", "MX", "AR", "IN"],
    )
    rows = []
    for least in (10**9, 30, 10):
        for part, some in (("all countries", has), ("without the nine largest", has & ~big)):
            for title, s in (("none", None), ("exact place", seen), ("country", wide)):
                d = Places(b, b.listed(least), s or seen)
                term = d.factor("common", **CHOSEN) if s else np.zeros(d.s.shape)
                rows.append(
                    told(d, term, d.use & some, names=len(d.k), finds_in=part, knows=title)
                )
    written("country", rows)


def imported():
    b, seen = loaded()
    lat, lon = seen["lat"], seen["lon"]
    rng = np.random.default_rng(5)
    a, o = np.radians(lat), np.radians(lon)
    far = np.empty(len(lat), int)
    for i in range(len(lat)):
        d = 6371 * np.arccos(
            np.clip(
                np.sin(a[i]) * np.sin(a) + np.cos(a[i]) * np.cos(a) * np.cos(o - o[i]), -1, 1
            )
        )
        far[i] = rng.choice(np.flatnonzero(d > 5000))
    moved = dict(seen) | {"bent-75": seen["bent-75"][far]}
    rows = []
    for least in (10**9, 30, 10):
        for floor in (0.01, 0.03, 0.1):
            for title, s in (("none", None), ("right", seen), ("wrong continent", moved)):
                if s is None and floor != 0.01:
                    continue
                d = Places(b, b.listed(least), s or seen)
                term = (
                    d.factor("common", **(CHOSEN | dict(floor=floor)))
                    if s
                    else np.zeros(d.s.shape)
                )
                rows.append(
                    told(
                        d,
                        term,
                        d.use & ~halves(d, 19),
                        names=len(d.k),
                        floor=floor if s else "",
                        place=title,
                    )
                )
    written("imported", rows)


def lists():
    b, seen = loaded()
    rows = []
    for least in (10**9, 100, 60, 30, 20, 10, 5, 2, 1):
        for title in ("none", "place"):
            d = Places(b, b.listed(least), seen)
            term = d.factor("common", **CHOSEN) if title == "place" else np.zeros(d.s.shape)
            some = d.use & ~halves(d, 19)
            everyone = d.finds & ~halves(d, 19)
            right = ((d.s * HEAT + term).argmax(1) == d.target) & d.use
            rows.append(
                told(
                    d,
                    term,
                    some,
                    least=least if least < 10**9 else "",
                    names=len(d.k),
                    place=title,
                )
                | dict(right_of_all=round(100 * float(right[everyone].mean()), 1))
            )
    written("lists", rows)


if __name__ == "__main__":
    kernels(75)
    dict(leak=leak, country=country, imported=imported, lists=lists)[sys.argv[1]]()
