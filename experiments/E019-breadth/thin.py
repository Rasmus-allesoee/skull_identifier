"""Do the finds that had been left out make the thin names better, and what do they cost the northern ones?

Reads what kaggle/refit.py stored for each arm and names the development finds with it, alone and with the place. Places, limits and halves are those of careful.py.
thin.py read              reads the maps of all names at every development find, a few names at a time
thin.py FOLDER [ARM...] [out=NAME]   scores the arms and writes results/E019/NAME.csv, thin.csv if none is named. ARM@20 lets the colour half speak about every name with 20 finds, where the pair of E018 asked for 60
                          ARM:EYE+EYE names the eyes, such as all:learn-scans.grey+learn-scans.colour. They count the same and speak about every name
                          BASE>LATER keeps the layer of the first arm as it is and takes only the names without a find from the second one. More can follow
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np
import place
from careful import levels, limit, world
from length import PLACE
from mistakes import FEW, SHARP, Bench
from place import EVERYWHERE, HOME, OUT, mixed

from skullid.species import SPECIES


def read(portion=60):
    """What place.prepare does, for every name that has a map and for the chosen width alone. Takes little memory."""
    known = json.loads((HOME / "names.json").read_text())
    with np.load(HOME / "seen.npz") as z:
        old = {k: z[k] for k in ("rows", "lat", "lon", "who")}
    b, names = Bench(), sorted(known)
    _, points = place.finds(b)
    at = {k: j for j, k in enumerate(names)}
    login, own, dots = {}, {}, {}
    for p in points.values():
        if p[3] and p[4]:
            login.setdefault(p[3], set()).add(p[4])
        if p[0] in at:
            dots.setdefault(at[p[0]], []).append(p[1:])
            y, x = place.cell(p[1], p[2])
            for w in {p[3] or p[4], p[4] or p[3]}:
                mine = own.setdefault(at[p[0]], {}).setdefault(w, {})
                mine[int(y), int(x)] = mine.get((int(y), int(x)), 0) + 1
    y, x = place.cell(old["lat"], old["lon"])
    down, across = place.kernels(75)
    seen, bones = (np.zeros((len(y), len(names)), np.float32) for _ in range(2))
    total, there = np.zeros(len(names)), lambda k: (HOME / "grids" / f"{k}.npz").exists()
    pairs = [(v["part_of"], k) for k, v in known.items() if v["part_of"] in at]
    here = {}
    for i, w in enumerate(old["who"]):
        here.setdefault(str(w), []).append(i)
    for a in range(0, len(names), portion):
        some = names[a : a + portion]
        kin = place.together(some, pairs)
        maps = np.stack(
            [
                place.grid(k) if there(k) else np.zeros((place.ROWS, place.COLUMNS), np.float32)
                for k in kin
            ]
        )
        place.apart(maps, {k: i for i, k in enumerate(kin)}, known)  # GBIF counts some under another of our names too
        maps = maps[: len(some)]
        bent = np.log1p(maps)
        total[a : a + len(some)] = bent.sum((1, 2))
        seen[:, a : a + len(some)] = place.smooth(bent, 75)[:, y, x].T
        for j in range(len(some)):
            for w, mine in own.get(a + j, {}).items():
                for i in here.get(w, ()):
                    for (cy, cx), n in mine.items():
                        had = maps[j, cy, cx]
                        seen[i, a + j] -= (
                            (np.log1p(had) - np.log1p(max(had - n, 0)))
                            * down[y[i], cy]
                            * across[y[i], (x[i] - cx) % place.COLUMNS]
                        )
    la, lo = np.radians(old["lat"]), np.radians(old["lon"])
    for j, some in dots.items():
        pa, po = np.radians([p[0] for p in some]), np.radians([p[1] for p in some])
        c = np.sin(la)[:, None] * np.sin(pa) + np.cos(la)[:, None] * np.cos(pa) * np.cos(
            po - lo[:, None]
        )
        near = np.exp(-((6371 * np.arccos(np.clip(c, -1, 1)) / PLACE["width"]) ** 2) / 2)
        for q, p in enumerate(some):  # not the finder's own
            for w in (
                {p[2]} | {w for w, names_of in login.items() if p[3] and p[3] in names_of}
                if p[3]
                else {p[2]}
            ):
                near[here.get(w, []), q] = 0
        bones[:, j] = near.sum(1)
    np.savez_compressed(
        HOME / "seen-every.npz",
        names=np.array(names),
        total=total,
        **{"bent-75": seen.clip(0), f"bones-{PLACE['width']}": bones},
        **old,
    )
    print(len(names), "names read at", len(y), "finds")


def in_order(stored, rows):
    """Where the development finds of the old bench lie in what an arm stored. Runs of learn.py list them in an order of their own."""
    if "files" not in stored or not str(stored["files"][0]):
        return rows
    names = json.loads(Path("runs/E018/colour/names.json").read_text())
    files = [n for n, r in zip(names["names"], names["rows"], strict=True) if r["role"] == "check"]
    at = {str(n): i for i, n in enumerate(stored["files"])}
    return np.array([at[files[i]] for i in rows])


def as_before(names):
    """The spelling of the bench for animals that january.py brought under one name."""
    truth = {r["label"] for r in json.loads(Path("runs/E018/colour/names.json").read_text())["rows"]}
    with open("runs/E019/upload/january/twins.csv") as f:
        old = {r["label"]: r["name"] for r in csv.DictReader(f) if r["name"] in truth and r["label"] not in truth}
    if isinstance(names, dict):
        return {old.get(k, k): v for k, v in names.items()}
    return [old.get(k, k) for k in names]


class Arm:
    """The scores of one arm for the development finds that have a place."""

    def __init__(self, folder, arm, seen, rows):
        arm, _, few = arm.partition("@")
        arm, _, eyes = arm.partition(":")
        self.few = 0 if eyes else int(few or FEW)
        eyes = eyes.split("+") if eyes else ["free-a", "grey"]
        stored = [np.load(Path(folder) / f"{arm}-{eye}.npz") for eye in eyes]
        self.names = [str(k) for k in stored[0]["names"]]
        if any(self.names != [str(k) for k in z["names"]] for z in stored):
            raise ValueError("The eyes know different names")
        self.eyes = [z["scores"][in_order(z, rows)] for z in stored]
        self.finds = json.loads((Path(folder) / f"{arm}-{eyes[-1]}-finds.json").read_text())
        self.names, self.finds = (as_before(x) for x in (self.names, self.finds))
        at = {str(k): i for i, k in enumerate(seen["names"])}
        self.at = np.array([at.get(k, -1) for k in self.names])
        self.seen = seen

    def pair(self, keep):
        k = np.array(self.names)[keep]
        if not self.few:
            return k, sum(s[:, keep] for s in self.eyes) / len(self.eyes) * SHARP
        a, b = (s[:, keep] for s in self.eyes)
        few = np.array([self.finds.get(x, 0) < self.few for x in k])
        shift = b[:, ~few].max(1) - a[:, ~few].max(1)
        return k, np.where(few, b, (a + shift[:, None] + b) / 2) * SHARP

    def place(self, keep):
        i = self.at[keep]
        k = np.array(self.names)[keep]
        sightings, bones = (
            np.where(i >= 0, self.seen[f][:, i], 0)
            for f in ("bent-75", f"bones-{PLACE['width']}")
        )
        everywhere = np.isin(k, EVERYWHERE)
        unknown = (np.where(i >= 0, self.seen["total"][i], 0) == 0) & ~everywhere
        x = mixed(sightings, bones, everywhere, unknown, PLACE)
        x = (x / x.max(1, keepdims=True)) ** PLACE["power"]
        return np.log(PLACE["floor"] + (1 - PLACE["floor"]) * x)


class Joined(Arm):
    """An arm that knows more names than another, without moving the scores of the names that finders photograph.

    Those keep the scores of the base. Names that it does not know, or knows without a find, come from the later arm, moved per picture so that the best of the
    kept names scores the same in both.
    """

    def __init__(self, base, later):
        kept = [k for k in base.names if base.finds.get(k, 0)]
        added = [k for k in later.names if k not in set(kept)]
        if set(kept) - set(later.names) or set(base.names) - set(kept) - set(added):
            raise ValueError("The later arm has to know every name of the base")
        i, j, new = [base.names.index(k) for k in kept], [later.names.index(k) for k in kept], [later.names.index(k) for k in added]
        self.eyes = [np.c_[x[:, i], y[:, new] + (x[:, i].max(1) - y[:, j].max(1))[:, None]] for x, y in zip(base.eyes, later.eyes, strict=True)]
        self.names, self.few, self.seen = kept + added, base.few, base.seen
        self.finds = later.finds | base.finds
        self.at = np.r_[base.at[i], later.at[new]]


def arm_of(folder, arm, seen, rows):
    first, *later = (Arm(folder, x, seen, rows) for x in arm.split(">"))
    for x in later:
        first = Joined(first, x)
    return first


def main(folder, *arms):
    name = next((a[4:] for a in arms if a.startswith("out=")), "thin")
    arms = [a for a in arms if not a.startswith("out=")]
    b = Bench()
    with np.load(HOME / "seen-every.npz") as z:
        seen = {k: z[k] for k in z}
    rows = seen["rows"]
    truth, finds, who, listed = b.truth[rows], b.finds[rows], seen["who"], world()
    people = np.unique(who)
    first = np.isin(
        who, np.random.default_rng(19).choice(people, len(people) // 2, replace=False)
    )
    old = np.isin(truth, list(SPECIES))
    kin = {r["name"]: r["family"] for r in listed.values()} | {
        k: v["family"]
        for k, v in json.loads((HOME / "names.json").read_text()).items()
        if k not in listed
    }
    today = lambda k: listed[k]["species"] if k in listed else k  # noqa: E731

    def groups(ks):
        return [
            np.array([today(k) for k in ks]),
            np.array([today(k).split()[0] for k in ks]),
            np.array([kin.get(k) or k for k in ks]),
        ]  # noqa: E731

    share = lambda m: round(100 * float(m.mean()), 1) if m.size else ""  # noqa: E731
    out = []
    for arm in arms or (
        "old",
        *(f"{a}@{n}" for a in ("old", "all", "all400", "half") for n in (20, 60)),
    ):
        a = arm_of(folder, arm, seen, rows)
        short, full = np.isin(a.names, list(SPECIES)), np.ones(len(a.names), bool)
        # In whole numbers beside the shares, since the rule asks for half a point.
        k, s = a.pair(short)
        row = dict(
            arm=arm,
            names=len(a.names),
            northern_33=share((k[s.argmax(1)] == truth)[finds & old]),
        )
        k, s = a.pair(full)
        s = s + a.place(full)
        hit = k[s.argmax(1)] == truth
        thin = np.array([a.finds.get(t, 0) < 30 for t in truth])
        base = getattr(main, "thin", None)
        main.thin = base if base is not None else thin  # thin as it was before the new finds
        row |= dict(
            northern_place=share(hit[finds & old]),
            others_place=share(hit[finds & ~old]),
            thin_place=share(hit[finds & main.thin]),
            all_place=share(hit[finds]),
            northern_right=int(hit[finds & old].sum()),
            others_right=int(hit[finds & ~old].sum()),
            northern_second=share(hit[finds & old & ~first]),
            others_second=share(hit[finds & ~old & ~first]),
        )
        found, right = levels(s, groups(k)), []
        right = [name == t for (name, _), t in zip(found, groups(truth), strict=True)]
        some, limits = finds & first, []
        for (_, sure), ok in zip(found, right, strict=True):
            limits.append(round(limit(sure[some], ok[some]), 3))
            some = some & (sure < limits[-1])
        said = np.select(
            [sure >= v for (_, sure), v in zip(found, limits, strict=True)], [0, 1, 2], 3
        )
        test = finds & ~first
        good = sum(int(right[i][test & (said == i)].sum()) for i in range(3))
        row |= {
            f"says_{n}": share(said[test] == i)
            for i, n in enumerate(("species", "genus", "family", "nothing"))
        }
        row |= dict(
            right_when_it_speaks=round(100 * good / int((test & (said < 3)).sum()), 1),
            limits=json.dumps(limits),
        )
        out.append(row)
        print(*(f"{x}={v}" for x, v in row.items()), flush=True)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    read() if sys.argv[1] == "read" else main(*sys.argv[1:])
