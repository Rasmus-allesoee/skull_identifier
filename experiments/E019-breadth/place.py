"""What the place of a find is worth, with open sighting maps as one more factor beside the picture.

place.py prepare   smooths the maps of maps.py and reads them off at every development find, without the finder's own records
place.py choose    compares the forms of the factor, chooses on half of the finders and scores the other half and regions left out

Run with PYTHONPATH=src .local/museum/bin/python. Rules in protocol.md.
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import numpy as np
from mistakes import Bench

HOME, OUT = Path("runs/E019/place"), Path("results/E019")
ROWS, COLUMNS = 256, 512  # squares of 0.7 degrees
KM = 111.2
WIDTHS = (75, 150, 300, 600)
EVERYWHERE = (
    "Bos taurus", "Canis familiaris", "Capra hircus", "Equus asinus", "Equus caballus", "Felis catus", "Ovis aries", "Sus scrofa",
    "Oryctolagus cuniculus", "Rattus norvegicus", "Rattus rattus", "Mus musculus",
)  # fmt: skip
BEND = dict(plain=lambda n: n, bent=np.log1p)


def cell(lat, lon):
    y = np.clip(((90 - np.asarray(lat, float)) * ROWS / 180).astype(int), 0, ROWS - 1)
    return y, ((np.asarray(lon, float) + 180) * COLUMNS / 360).astype(int) % COLUMNS


def grid(name, folder="grids"):
    with np.load(HOME / folder / f"{name}.npz") as z:
        out = np.zeros((ROWS, COLUMNS), np.float32)
        np.add.at(out, (z["y"] // 2, z["x"] // 2), z["n"])
    return out


def kernels(width):
    """Weights between rows, and between columns for the row of the target."""
    lat = 90 - (np.arange(ROWS) + 0.5) * 180 / ROWS
    down = np.exp(-(((lat[:, None] - lat[None]) * KM / width) ** 2) / 2)
    step = np.minimum(np.arange(COLUMNS), COLUMNS - np.arange(COLUMNS)) * 360 / COLUMNS
    across = np.exp(-((step[None] * np.cos(np.radians(lat))[:, None] * KM / width) ** 2) / 2)
    return down.astype(np.float32), across.astype(np.float32)


def smooth(maps, width):
    """Records around every square, those next to it counting fully and those one width away 0.6."""
    down, across = kernels(width)
    turned = np.fft.rfft(across, axis=1)
    out = np.empty_like(maps)
    for a in range(0, len(maps), 40):
        some = np.einsum("yz,kzx->kyx", down, maps[a : a + 40])
        out[a : a + 40] = np.fft.irfft(np.fft.rfft(some, axis=2) * turned, n=COLUMNS, axis=2)
    return out.clip(0)


def finds(b):
    """Record, place and finder of every development photograph, and every bone record anybody listed."""
    leads, points = {}, {}
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        if r["where"]:
            leads[str(r["record"])] = (*r["where"], r["who"])
            points[str(r["record"])] = (r["label"], *r["where"], r["who"], "")
    names = json.loads((HOME / "names.json").read_text())
    ours = {v["species"]: k for k, v in names.items() if v["species"]} | {k: k for k in names}
    for line in open(HOME / "bones.jsonl"):
        r = json.loads(line)
        if r["decimalLatitude"] is None or not r["species"]:
            continue
        old = points.get(r["catalogNumber"])
        label = old[0] if old else ours.get(r["species"], r["species"])
        who = old[3] if old else ""
        points[r["catalogNumber"]] = (
            label,
            r["decimalLatitude"],
            r["decimalLongitude"],
            who,
            r["rightsHolder"] or "",
        )
    return leads, points


def split(maps, whole, part):
    """Tell two species apart that GBIF counts under one name. The records of the part come out of the whole.

    Where GBIF does not know the part at all, its map is only a copy. Then the whole keeps everything and the place of the part counts as unknown.
    """
    if np.array_equal(maps[whole], maps[part]):
        maps[part] = 0
    else:
        maps[whole] = (maps[whole] - maps[part]).clip(0)


def together(some, pairs):
    """some, and behind them all that share records with one of them. Then apart can work on a few maps at a time. pairs holds (whole, part)."""
    whole = {w for w, p in pairs if p in set(some)}
    return list(some) + sorted((whole | {p for w, p in pairs if w in {*some, *whole}}) - set(some))


def apart(maps, at, known=None):
    """Take the maps of species that GBIF counts under another of our names out of that one. Copies go first, while the maps are whole.

    at says which map belongs to a name. Several names can share one.
    """
    known = known or json.loads((HOME / "names.json").read_text())
    pairs = {(at[v["part_of"]], at[k]) for k, v in known.items() if v["part_of"] in at and k in at}
    pairs = sorted((not np.array_equal(maps[i], maps[j]), i, j) for i, j in pairs if i != j)
    for _, whole, part in pairs:
        split(maps, whole, part)


def prepare():
    b = Bench()
    names = [str(k) for k in b.names]
    maps = np.stack(
        [
            grid(k)
            if (HOME / "grids" / f"{k}.npz").exists()
            else np.zeros((ROWS, COLUMNS), np.float32)
            for k in names
        ]
    )
    apart(maps, {k: i for i, k in enumerate(names)})
    leads, points = finds(b)
    record = records(b)
    here = [i for i, f in enumerate(b.files) if record.get(f) in leads]
    lat, lon, who = zip(*(leads[record[b.files[i]]] for i in here), strict=True)
    y, x = cell(lat, lon)
    at = {k: j for j, k in enumerate(names)}
    # What each finder recorded, by species and square, so that it can be taken out.
    held = {r: p[4] for r, p in points.items() if p[4]}
    login = defaultdict(set)
    for p in points.values():
        if p[3] and p[4]:
            login[p[3]].add(p[4])
    own = defaultdict(Counter)
    for label, la, lo, w, h in points.values():
        if label in at:
            cy, cx = cell(la, lo)
            own[w or h][at[label], int(cy), int(cx)] += 1
            if w and h:
                own[h][at[label], int(cy), int(cx)] += 1
    out = dict(
        names=np.array(names),
        rows=np.array(here),
        lat=np.array(lat),
        lon=np.array(lon),
        who=np.array(who),
    )
    out["total"] = maps.sum((1, 2))
    for bend, f in BEND.items():
        bent = f(maps)
        out[f"total-{bend}"] = bent.sum((1, 2))
        for width in WIDTHS:
            wide = smooth(bent, width)
            seen = wide[:, y, x].T.copy()
            down, across = kernels(width)
            for i, w in enumerate(who):
                mine = own[w]
                for (k, cy, cx), n in mine.items():
                    had = maps[k, cy, cx]
                    less = f(had) - f(max(had - n, 0))
                    seen[i, k] -= less * down[y[i], cy] * across[y[i], (x[i] - cx) % COLUMNS]
            out[f"{bend}-{width}"] = seen.clip(0).astype(np.float32)
            print(bend, width, "done", flush=True)
    # The same for bones, from the points themselves.
    keep = [p for p in points.values() if p[0] in at]
    label = np.array([at[p[0]] for p in keep])
    pa, po = np.radians([p[1] for p in keep]), np.radians([p[2] for p in keep])
    pw, ph = np.array([p[3] for p in keep]), np.array([p[4] for p in keep])
    for width in WIDTHS:
        out[f"bones-{width}"] = np.zeros((len(here), len(names)), np.float32)
    for i in range(len(here)):
        a, o = np.radians(lat[i]), np.radians(lon[i])
        d = 6371 * np.arccos(
            np.clip(np.sin(a) * np.sin(pa) + np.cos(a) * np.cos(pa) * np.cos(po - o), -1, 1)
        )
        away = (pw != who[i]) & ~np.isin(ph, list(login[who[i]]) or ["-"])
        for width in WIDTHS:
            out[f"bones-{width}"][i] = np.bincount(
                label[away], np.exp(-((d[away] / width) ** 2) / 2), len(names)
            )
    out["bones_all"] = np.bincount(label, minlength=len(names))
    np.savez_compressed(HOME / "seen.npz", **out)
    print(
        len(here),
        "finds with a place,",
        len(points),
        "bone records,",
        len(held),
        "with the name of the finder",
    )


def records(b):
    from skullbench import sets

    out = {
        f"{r['set']}/{r['key']}.jpg": str(r["record"])
        for r in csv.DictReader(open("runs/E017/upload/bank/bank.csv"))
    }
    for s in (
        "tuning-confirmation-v1",
        "tuning-strangers-v1",
        "views-strangers-v1",
        "views-confirmation-v1",
    ):
        for r in sets.records_of(s):
            out.setdefault(f"{s}/{r['key']}.jpg", str(r.get("record", "")))
    return out


def mixed(sightings, bones, everywhere, unknown, how):
    """How likely each name is at each place. Bone finds count one by one, and the sightings stand for a handful more."""
    x = sightings / sightings.max(1, keepdims=True).clip(1e-9)
    x = np.where(unknown, np.median(x, 1)[:, None], x)
    x = np.where(everywhere, np.maximum(x, how["farm"]), x)
    x = 1e-4 + (1 - 1e-4) * x / x.max(1, keepdims=True)
    return bones + how["trust"] * x / x.sum(1, keepdims=True)


class Places:
    """What prepare stored, for one list of names."""

    def __init__(self, b, names, seen):
        self.j, self.k, s = b.pair(names)
        self.rows = seen["rows"]
        self.s = s[self.rows]
        self.truth, self.finds = b.truth[self.rows], b.finds[self.rows]
        self.old = b.old[self.rows]
        self.use = np.isin(self.truth, self.k) & self.finds
        self.target = np.searchsorted(
            self.k, np.where(np.isin(self.truth, self.k), self.truth, self.k[0])
        )
        self.seen, self.who = seen, seen["who"]
        self.lat, self.lon = seen["lat"], seen["lon"]
        self.everywhere = np.isin(self.k, EVERYWHERE)
        self.unknown = (seen["total"][self.j] == 0) & ~self.everywhere
        self.near = np.where(b.near[self.rows][:, self.j], 0, np.log(0.05))
        self.common = 1 + seen["bones_all"][self.j]
        self.shares = {}

    def share(self, bend, width):
        """Share of all records near the find that belong to each name of the list."""
        if (bend, width) not in self.shares:
            x = self.seen[f"{bend}-{width}"]
            self.shares[bend, width] = x[:, self.j] / x.sum(1, keepdims=True).clip(1e-6)
        return self.shares[bend, width]

    def inside(self, bend, width, least):
        """1 where a name is at home, 0 where it is not, and in between around the least share."""
        x = self.share(bend, width)
        q = x / (x + least)
        return np.where(self.everywhere, 1, np.where(self.unknown, 0.5, q))

    def factor(self, form, **how):
        if form == "none":
            return np.zeros(self.s.shape)
        if form == "rough":
            return self.near
        if form == "range":
            return np.log(
                how["floor"]
                + (1 - how["floor"]) * self.inside(how["bend"], how["width"], how["least"])
            )
        if form == "common":
            x = self.share(how["bend"], how["width"]) * self.rate(how["bend"]) ** how["found"]
            top = x.max(1, keepdims=True)
            x = np.where(self.unknown, np.median(x, 1)[:, None], x)
            return self.floored(
                np.where(self.everywhere, np.maximum(x, how["farm"] * top), x), how
            )
        if form == "both":
            sightings, bones = (
                self.seen["bent-75"][:, self.j],
                self.seen[f"bones-{how['width']}"][:, self.j],
            )
            return self.floored(
                mixed(sightings, bones, self.everywhere, self.unknown, how), how
            )
        home = self.inside("bent", 300, 0.001)
        start = home * self.common
        start /= start.sum(1, keepdims=True)
        x = self.seen[f"bones-{how['width']}"][:, self.j]
        x = (x + how["trust"] * start) / (x.sum(1, keepdims=True) + how["trust"])
        return self.floored(x, how)

    def rate(self, bend):
        """How much more often than others a species is photographed as bone, for each time it is seen at all."""
        seen = self.seen[f"total-{bend}"][self.j]
        rate = (self.seen["bones_all"][self.j] + 3) / (seen + np.median(seen))
        return rate / np.median(rate)

    @staticmethod
    def floored(x, how):
        """The most likely name counts fully, and an impossible one still as much as the floor."""
        x = (x / x.max(1, keepdims=True).clip(1e-12)) ** how["power"]
        return np.log(how["floor"] + (1 - how["floor"]) * x)


FORMS = dict(
    none=dict(),
    rough=dict(),
    range=dict(
        bend=list(BEND),
        width=WIDTHS,
        least=(1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2),
        floor=(0.01, 0.02, 0.05, 0.1),
    ),
    common=dict(
        bend=list(BEND),
        width=WIDTHS,
        power=(0.5, 0.75, 1.0),
        floor=(0.01, 0.02, 0.05),
        farm=(0.01, 0.03, 0.1),
        found=(0, 0.25, 0.5, 0.75),
    ),
    bones=dict(
        width=WIDTHS,
        trust=(3, 10, 30, 100),
        power=(0.5, 0.75, 1.0),
        floor=(0.01, 0.02, 0.05),
    ),
)
FORMS["both"] = dict(
    width=WIDTHS[:3],
    trust=(1, 3, 10, 30),
    power=(0.5, 0.75, 1.0),
    floor=(0.03,),
    farm=(0.01, 0.03),
    found=(0, 0.25, 0.5, 1.0),
)
HEATS = (0.7, 0.85, 1.0, 1.2, 1.4, 1.7)


def surprise(x, target):
    """How unexpected the right names were on average. One label in a hundred may be wrong."""
    x = x - x.max(1, keepdims=True)
    p = np.exp(x)
    p /= p.sum(1, keepdims=True)
    return float(-np.log(0.99 * p[np.arange(len(x)), target] + 0.01 / x.shape[1]).mean())


def choose_one(d, form, some):
    """The settings of one form with the least surprise on some finds, and that surprise."""
    grid, best = FORMS[form], (np.inf, None, None)
    for values in product(*grid.values()):
        how = dict(zip(grid, values, strict=True))
        term = d.factor(form, **how)[some]
        for heat in HEATS:
            now = surprise(d.s[some] * heat + term, d.target[some])
            if now < best[0]:
                best = now, how, heat
    return best


def report(d, x, some):
    hit = x.argmax(1) == d.target
    three = (x > np.take_along_axis(x, d.target[:, None], 1)).sum(1) < 3
    each = [
        hit[some & (d.truth == k)].mean()
        for k in np.unique(d.truth[some])
        if (some & (d.truth == k)).sum() >= 3
    ]
    share = lambda m: round(100 * float(hit[m].mean()), 1) if m.any() else ""  # noqa: E731
    return dict(
        finds=int(some.sum()),
        old=share(some & d.old),
        new=share(some & ~d.old),
        all=share(some),
        per_species=round(100 * float(np.mean(each)), 1),
        among_three=round(100 * float(three[some].mean()), 1),
    )


def halves(d, seed):
    people = np.unique(d.who)
    return np.isin(
        d.who, np.random.default_rng(seed).choice(people, len(people) // 2, replace=False)
    )


def loaded():
    b = Bench()
    with np.load(HOME / "seen.npz") as z:
        return b, {k: z[k] for k in z}


def choose(*lists):
    """All forms on the usual lists, or one form when it is named after a list."""
    b, seen = loaded()
    rows, forms = [], [x for x in lists if not x.isdigit()] or list(FORMS)
    lists = [x for x in lists if x.isdigit()]
    for least in map(int, lists or (10**9, 30, 10)):
        d = Places(b, b.listed(least), seen)
        first = halves(d, 19)
        europe = (d.lat > 34) & (d.lat < 72) & (d.lon > -25) & (d.lon < 45)
        for form in forms:
            for title, fit, test in (
                ("half", first, ~first),
                ("Europe unseen", ~europe, europe),
                ("only Europe seen", europe, ~europe),
            ):
                loss, how, heat = choose_one(d, form, d.use & fit)
                x = d.s * heat + d.factor(form, **how)
                row = dict(
                    names=len(d.k),
                    form=form,
                    chosen=title,
                    **report(d, x, d.use & test),
                    surprise=round(surprise(x[d.use & test], d.target[d.use & test]), 3),
                    heat=heat,
                )
                rows.append(row | dict(settings=json.dumps(how)))
                print(*row.values(), rows[-1]["settings"], flush=True)
    name = f"place-{lists[0]}-{len(forms)}.csv" if lists else "place.csv"
    with open((HOME if lists else OUT) / name, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    dict(prepare=prepare, choose=choose)[sys.argv[1]](*sys.argv[2:])
