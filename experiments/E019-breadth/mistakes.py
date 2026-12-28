"""Why the pair of E018 is wrong, and what place, size and a careful answer could win back.

Works on stored vectors of the development finds, trains nothing and takes about a minute. The place is a rough rule, the length
is made up from a table and the lengths of new names are guessed from body mass, so read the gains as a guide and not as a result.
Run from the project folder with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/mistakes.py
"""

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from skullbench import sets
from skullid import worlds
from skullid.species import SPECIES

FEW, SHARP = 60, 16  # as in the pair of E018
NEAR, ABSENT = 1500, 0.05  # km, and what a name without a record nearby is still worth
TABLE_ERROR, OUTLIER = 0.05, 0.05
OUT = Path("results/E019")
# Animals whose body mass PanTHERIA lacks or files under another name, in gram.
MASS = {
    "Canis familiaris": 20000,
    "Felis catus": 4000,
    "Bos taurus": 550000,
    "Ovis aries": 60000,
    "Capra hircus": 50000,
    "Equus caballus": 450000,
    "Equus asinus": 200000,
    "Neogale vison": 1000,
    "Neogale frenata": 200,
    "Cervus canadensis": 300000,
    "Notamacropus rufogriseus": 15000,
}
# Verdicts by eye on the 284 wrong answers. The name at the source does not fit the picture, or it shows a pelvis.
DOUBTFUL = {217, 221, 157, 228, 270, 510, 153, 174, 314, 313, 488, 97, 92, 303, 462, 282}


def vectors(folder):
    names = json.loads(Path(folder, "names.json").read_text())
    x = sum(np.load(f"{folder}/tuned-{w}.npy").astype(np.float32) for w in ("photo", "alone"))
    model = np.load(f"{folder}/model-both.npz")
    x /= np.linalg.norm(x, axis=1, keepdims=True).clip(1e-6)
    return names, x, {k: model[k] for k in model}


def by_species(model, x):
    """Similarity to every species, joined over the sides a species was taught from."""
    s = np.concatenate(
        [np.asarray(worlds.scores(model, x[a : a + 256])) for a in range(0, len(x), 256)]
    )
    blend, label = float(model["blend"]), np.array([str(k) for k in model["names"]])
    names = np.array(sorted(set(label)))
    out = np.empty((len(x), len(names)))
    for j, k in enumerate(names):
        v = s[:, label == k] * blend
        top = v.max(1)
        out[:, j] = (top + np.log(np.exp(v - top[:, None]).sum(1))) / blend
    return names, out


def places(photographs, names):
    """Which species somebody else photographed as bone within NEAR km. All of them where the place is unknown."""
    at, where, points, seen = {k: i for i, k in enumerate(names)}, {}, [], set()
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        if not r["where"]:
            continue
        where[str(r["record"])] = (r["where"], r["who"])
        if r["label"] in at and (r["record"], r["label"]) not in seen:
            seen.add((r["record"], r["label"]))
            points.append((*np.radians(r["where"]), at[r["label"]], r["who"]))
    lat, lon, label, who = (np.array(c) for c in zip(*points, strict=True))
    record = {
        f"{r['set']}/{r['key']}.jpg": r["record"]
        for r in csv.DictReader(open("runs/E017/upload/bank/bank.csv"))
    }
    for s in (
        "tuning-confirmation-v1",
        "tuning-strangers-v1",
        "views-strangers-v1",
        "views-confirmation-v1",
    ):
        for r in sets.records_of(s):
            record.setdefault(f"{s}/{r['key']}.jpg", r.get("record", ""))
    near, known = (
        np.ones((len(photographs), len(names)), bool),
        np.zeros(len(photographs), bool),
    )
    for i, n in enumerate(photographs):
        found = where.get(str(record.get(n, "")))
        if not found:
            continue
        a, b = np.radians(found[0])
        d = 6371 * np.arccos(
            np.clip(np.sin(a) * np.sin(lat) + np.cos(a) * np.cos(lat) * np.cos(lon - b), -1, 1)
        )
        near[i] = np.bincount(label[(d < NEAR) & (who != found[1])], minlength=len(names)) > 0
        known[i] = True
    return near, known


def lengths(names):
    """Typical log length per name, measured or judged for the old names and guessed from body mass for the rest."""
    held = json.loads(
        str(np.load("runs/models/north-33-pair.npz", allow_pickle=True)["settings"])
    )["lengths"]
    mass = {}
    for r in csv.DictReader(open("runs/E019/pantheria.txt", encoding="latin1"), delimiter="\t"):
        if float(r["5-1_AdultBodyMass_g"]) > 0:
            mass[r["MSW05_Binomial"]] = float(r["5-1_AdultBodyMass_g"])
    mass.update(MASS)
    genus = defaultdict(list)
    for k, v in mass.items():
        genus[k.split()[0]].append(math.log(v))
    both = [k for k in held["centres"] if k in mass]
    slope, start = np.polyfit(
        [math.log(mass[k]) for k in both], [held["centres"][k] for k in both], 1
    )

    def one(k):
        if k in held["centres"]:
            return held["centres"][k]
        g = genus.get(k.split()[0])
        m = math.log(mass[k]) if k in mass else np.mean(g) if g else np.nan
        return start + slope * m

    return np.array([one(k) for k in names]), np.array(
        [held["own"].get(k, 0.12) for k in names]
    )


class Bench:
    def __init__(self):
        colour, x, mc = vectors("runs/E018/colour")
        grey, y, mg = vectors("runs/E018/grey/grey")
        rows, files = colour["rows"], colour["names"]
        check = [i for i, r in enumerate(rows) if r["role"] == "check"]
        there = {n: i for i, n in enumerate(grey["names"])}
        self.names, self.colour = by_species(mc, x[check])
        _, self.grey = by_species(mg, y[[there[files[i]] for i in check]])
        self.files = [files[i] for i in check]
        self.truth, self.view, self.who = (
            np.array([str(rows[i][k]) for i in check]) for k in ("label", "view", "who")
        )
        self.finds = np.array([rows[i]["world"] == "finds" for i in check])
        teach = [r for r in rows if r["role"] == "teach"]
        self.depth = Counter(r["label"] for r in teach if r["world"] == "finds")
        self.all = Counter(r["label"] for r in teach)
        self.near, self.placed = places(self.files, self.names)
        self.centre, self.spread = lengths(self.names)
        self.families = json.loads(Path("runs/E017/taxa.json").read_text())
        self.old = np.isin(self.truth, list(SPECIES))

    def family(self, k):
        return (self.families.get(k) or ["", k])[1]

    def listed(self, least):
        return [k for k in self.names if k in SPECIES or self.all[k] >= least]

    def pair(self, names):
        """The answer of the pair among these names, as in evidence.guarded."""
        j = np.isin(self.names, names)
        k, a, b = self.names[j], self.colour[:, j], self.grey[:, j]
        few = np.array([self.depth[x] < FEW for x in k])
        shift = b[:, ~few].max(1) - a[:, ~few].max(1)
        return j, k, np.where(few, b, (a + shift[:, None] + b) / 2) * SHARP


def causes(b, least):
    names = b.listed(least)
    j, k, s = b.pair(names)
    use = np.isin(b.truth, names) & b.finds
    told = k[s.argmax(1)]
    bad = np.flatnonzero(use & (told != b.truth))
    at = {n: i for i, n in enumerate(b.names)}
    own = s[np.arange(len(s)), [list(k).index(t) if t in names else 0 for t in b.truth]]
    rank = (s > own[:, None]).sum(1) + 1
    apart = np.array([abs(b.centre[at[b.truth[i]]] - b.centre[at[told[i]]]) for i in bad])
    size, bit = apart >= math.log(1.25), (apart >= math.log(1.12)) & (apart < math.log(1.25))
    away = np.array([b.near[i, at[b.truth[i]]] and not b.near[i, at[told[i]]] for i in bad])
    out = {
        "photographs": int(use.sum()),
        "wrong": len(bad),
        "right name second or third": int((rank[bad] <= 3).sum()),
        "size differs by a quarter or more": int(size.sum()),
        "size differs by an eighth to a quarter": int(bit.sum()),
        "given name never recorded within 1500 km": int(away.sum()),
        "size or place would tell": int((size | away).sum()),
        "neither would": int((~size & ~away).sum()),
        "same genus": int(sum(b.truth[i].split()[0] == told[i].split()[0] for i in bad)),
        "same family": int(sum(b.family(b.truth[i]) == b.family(told[i]) for i in bad)),
    }
    for title, low, high in (
        ("under 60 finds", 0, 60),
        ("60 to 300 finds", 60, 300),
        ("over 300 finds", 300, 10**9),
    ):
        group = use & np.array([low <= b.depth[t] < high for t in b.truth])
        out[f"wrong share, {title}"] = f"{(group & (told != b.truth)).sum()} of {group.sum()}"
    return out


def score(x, target, use, old):
    hit, third = (
        x.argmax(1) == target,
        (x > np.take_along_axis(x, target[:, None], 1)).sum(1) < 3,
    )
    new = use & ~old
    return [
        round(float(v), 3)
        for v in (
            hit[use & old].mean(),
            hit[new].mean() if new.any() else np.nan,
            third[use].mean(),
        )
    ]


def evidence(b, draws=5):
    rows, rng = [], np.random.default_rng(0)
    for least in (10**9, 30, 10):
        names = [k for k in b.listed(least) if np.isfinite(b.centre[list(b.names).index(k)])]
        j, k, s = b.pair(names)
        use = np.isin(b.truth, names) & b.finds & b.placed
        target = np.array([list(k).index(t) if t in names else 0 for t in b.truth])
        place = np.where(b.near[:, j], 0, np.log(ABSENT)) * b.placed[:, None]
        arms = {("photograph", ""): [s], ("photograph", "place"): [s + place]}
        for how, error in (("ruler", 0.03), ("rough", 0.15)):
            for _ in range(draws):
                true = (
                    b.centre[j][target]
                    + rng.normal(0, b.spread[j][target])
                    + rng.normal(0, error, len(target))
                )
                table = b.centre[j] + rng.normal(0, TABLE_ERROR, j.sum())
                wide = np.sqrt(b.spread[j] ** 2 + error**2 + TABLE_ERROR**2)
                size = np.log(
                    (1 - OUTLIER) * np.exp(-0.5 * ((true[:, None] - table) / wide) ** 2) / wide
                    + OUTLIER * 0.3
                )
                arms.setdefault((how, ""), []).append(s + size)
                arms.setdefault((how, "place"), []).append(s + place + size)
        for (what, where), tries in arms.items():
            old, new, three = np.mean([score(x, target, use, b.old) for x in tries], 0)
            row = dict(
                names=len(names),
                length=what if what != "photograph" else "none",
                place=where or "none",
            )
            rows.append(
                row
                | dict(
                    old_names=round(old, 3),
                    new_names=round(new, 3),
                    among_three=round(three, 3),
                )
            )
    return rows


def shares(s, heat):
    p = np.exp((s - s.max(1)[:, None]) * heat)
    return p / p.sum(1)[:, None]


def ranks(b, wanted=0.9):
    """Name the lowest rank that is right as often as wanted. Limits come from half of the finders and are tried on the rest."""
    rows, rng = [], np.random.default_rng(3)
    people = np.unique(b.who)
    half = np.isin(b.who, rng.choice(people, len(people) // 2, replace=False))
    for least in (30, 10):
        names = b.listed(least)
        j, k, s0 = b.pair(names)
        use = np.isin(b.truth, names) & b.finds
        fit, test = use & half, use & ~half
        target = np.array([list(k).index(t) if t in names else 0 for t in b.truth])
        levels = [k, np.array([x.split()[0] for x in k]), np.array([b.family(x) for x in k])]
        for where in ("none", "place"):
            s = s0 + (
                np.where(b.near[:, j], 0, np.log(ABSENT)) * b.placed[:, None]
                if where == "place"
                else 0
            )

            heat = min(
                np.linspace(0.4, 2, 33),
                key=lambda t, s=s: -np.log(shares(s, t)[fit, target[fit]].clip(1e-9)).mean(),
            )
            p, held, right, passed = shares(s, heat), [], [], []
            for g in levels:
                u = np.unique(g)
                q = np.stack([p[:, g == x].sum(1) for x in u], 1)
                ok = u[q.argmax(1)] == g[target]
                order = np.argsort(-q.max(1)[fit])
                good = np.flatnonzero(
                    np.cumsum(ok[fit][order]) / np.arange(1, fit.sum() + 1) >= wanted
                )
                limit = q.max(1)[fit][order][good[-1]] if len(good) else 2
                held.append(q.max(1)), right.append(ok), passed.append(q.max(1) >= limit)
            level = np.where(passed[0], 0, np.where(passed[1], 1, np.where(passed[2], 2, 3)))
            row = dict(names=len(names), place=where)
            row |= {
                f"forced_{n}": round(float(r[test].mean()), 3)
                for n, r in zip(("species", "genus", "family"), right, strict=True)
            }
            for i, n in enumerate(("species", "genus", "family")):
                here = test & (level == i)
                row |= {
                    f"says_{n}": round(float(here.sum() / test.sum()), 3),
                    f"{n}_right": round(float(right[i][here].mean()), 3) if here.any() else "",
                }
            rows.append(row)
    return rows


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    b = Bench()
    short, long = causes(b, 10**9), causes(b, 30)
    judged = json.loads(Path("runs/E019/judged.json").read_text())
    state = {
        k: Counter(r["state"] == "w" for r in judged if r["kind"] == k)
        for k in ("wrong", "right")
    }
    short["skull broken, hidden or cut off, wrong answers"] = (
        f"{state['wrong'][False]} of {sum(state['wrong'].values())}"
    )
    short["the same, random right answers"] = (
        f"{state['right'][False]} of {sum(state['right'].values())}"
    )
    short["name at the source doubtful or no skull"] = sum(
        r["kind"] == "wrong" and r["tile"] in DOUBTFUL for r in judged
    )
    write(
        "mistakes.csv",
        [dict(count=k, names_33=v, names_101=long.get(k, "")) for k, v in short.items()],
    )
    write("evidence.csv", evidence(b))
    write("ranks.csv", ranks(b))
    for f in ("mistakes.csv", "evidence.csv", "ranks.csv"):
        print(f"\n{f}\n{(OUT / f).read_text()}")


if __name__ == "__main__":
    main()
