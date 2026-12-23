"""Divide observers, then crop and lock four sets. No encoder runs here.

freeze15.py [--write]. The unseen confirmation is drawn first, in hash order, from late uploads by
finders who appear in no earlier set. References get everything that is left.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from leads15 import LATE, TEACH, UNTAUGHT
from select15 import full, rounds

from skullbench import sets
from skullbench.common import digest, orientations, rows, write
from skullbench.north import THIRTY as SPECIES

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E015")
EARLIER = (
    "naturalis-palatal-images-v1",
    "independent-palatal-v1",
    "confirm-fox-squirrel-v1",
    "fresh-palatal-v1",
    "north-references-v1",
    "north-confirmation-v1",
    "strangers-tuning-v1",
    "strangers-confirmation-v1",
)
SETS = dict(
    reference="deep-references-v1",
    confirmation="deep-confirmation-v1",
    teach="outside-references-v1",
    strangers="outside-confirmation-v1",
)
MOST = 12  # unseen finds per listed species
STRANGERS = 6  # unseen skulls per outside species
SMALLEST = 180  # pixels on the long side of a crop


def earlier():
    """Records of every earlier set, without opening their images."""
    return [r for n in EARLIER for r in json.loads((sets.ROOT / n / "records.json").read_text())]


def kept():
    """Reviewed photographs with their full records and decisions."""
    shown = [r for mine in rounds().values() for r in mine]
    listed = {(r["label"], r["record"], str(r["photo"])): r for r in shown}
    for d in rows(HERE / "review.csv"):
        r = listed[d["label"], d["record"], d["photo"]]
        yield dict(r, status=d["status"], quality=d["quality"], box=json.loads(d["box"]))


def divide(finds, known, held=None):
    """{(label, record): side}. Finders in known can only lend references.

    held counts the finds of earlier sets. At most half of all finds of a species are kept unseen.
    """
    side = dict.fromkeys(known, "reference")
    groups, out = defaultdict(list), {}
    for r in finds:
        groups[r["label"]].append(r)
    # The rarest species choose first. Species off the list come last.
    order = sorted(groups, key=lambda k: (k not in SPECIES, len(groups[k]), k))
    for label in order:
        pool = sorted(groups[label], key=lambda r: digest(f"E015:{label}:{r['record']}"))
        free = [r for r in pool if r["created"] >= LATE and r["catalog"] not in side]
        if label in SPECIES:
            goal = min(MOST, (len(pool) + (held or {}).get(label, 0)) // 2)
            goal -= sum(r["created"] >= LATE and side.get(r["catalog"]) == "confirmation" for r in pool)
        else:
            goal = STRANGERS if label in UNTAUGHT else min(STRANGERS, len(free) // 3)
        for r in free[: max(goal, 0)]:
            side[r["catalog"]] = "confirmation"
        for r in pool:
            where = side.setdefault(r["catalog"], "reference")
            if where == "confirmation" and r["created"] < LATE:
                where = "reserve"
            if label in UNTAUGHT and where == "reference":
                where = "reserve"  # these species must never teach
            if label not in SPECIES and where != "reserve":
                where = dict(reference="teach", confirmation="strangers")[where]
            out[label, r["record"]] = where
    return out


def nearest(hashes, fresh, most=60):
    """Closest pairs among all skulls that touch a new one, by reflected difference hash."""
    names = list(hashes)
    bits = lambda h: np.frombuffer(h.to_bytes(32, "big"), np.uint8)  # noqa: E731
    plain = np.stack([bits(hashes[k][0]) for k in names])
    where = {k: i for i, k in enumerate(names)}
    pairs = {}
    for k in fresh:
        for turned in hashes[k]:
            gap = np.bitwise_count(plain ^ bits(turned)).sum(1).astype(int)
            gap[where[k]] = 999
            for i in np.argsort(gap)[:2]:
                pair = tuple(sorted((k, names[i])))
                pairs[pair] = min(pairs.get(pair, 999), int(gap[i]))
    return sorted((d, a, b) for (a, b), d in pairs.items())[:most]


def spare():
    """Finds that E014 reviewed and never used, now references."""
    import csv

    folder = HERE.parent / "E014-thirty"
    sys.path.insert(0, str(folder))
    import finds14

    with (folder / "review.csv").open() as f:
        half = {d["key"]: d for d in csv.DictReader(f)}
    for r in finds14.chosen():
        d = half[r["key"]]
        if d["half"] == "reserve":
            yield dict(r, quality=d["quality"], box=json.loads(d["box"]))


if __name__ == "__main__":
    old = earlier()
    known = {r["catalog"] for r in old if str(r.get("catalog", "")).startswith("observer ")}
    known |= {r["catalog"] for r in spare()}  # they join the references below
    finds = [r for r in kept() if r["status"] == "keep"]
    held = Counter(r["label"] for r in old if r.get("kind") == "field")
    held += Counter(r["label"] for r in spare())
    half = divide(finds, known, held)
    records = defaultdict(list)
    for r in finds:
        records[half[r["label"], r["record"]]].append(r)
    count = defaultdict(Counter)
    for name, items in records.items():
        for r in items:
            count[r["label"]][name] += 1
    for label in (*sorted(SPECIES), *TEACH, *UNTAUGHT):
        print(f"{label:26}", dict(count[label]))
    print({k: len(v) for k, v in records.items()})
    if "--write" not in sys.argv:
        sys.exit()

    from boxes14 import full as full14

    everything, crops = defaultdict(list), {}
    sheets = OUT / "crops"  # one lossless crop per skull, so nothing large stays in memory
    sheets.mkdir(exist_ok=True)
    used = {r[f] for r in old for f in ("file", "pixels", "url") if r.get(f)}
    todo = [(name, r, full) for name in SETS for r in records[name]]
    todo += [("reference" if r["label"] in SPECIES else "teach", r, full14) for r in spare()]
    letter = dict(reference="r", confirmation="c", teach="t", strangers="s")
    for name, r, opened in sorted(todo, key=lambda x: (x[0], x[1]["label"], x[1]["record"])):
        im = opened(r)
        crop = im.crop(r["box"])
        if max(crop.size) < SMALLEST:
            print("too small", r["label"], r["record"])
            continue
        crop.thumbnail((1200, 1200))
        row = {k: v for k, v in r.items() if k not in ("n", "status", "key", "view")}
        row |= dict(key=f"15-{letter[name]}{len(everything[name]) + 1:04}", collection="iNaturalist")
        row |= dict(pixels=digest(crop.tobytes()))
        if {row["pixels"], row["url"]} & used:
            print("duplicate", r["label"], r["record"])
            continue
        used |= {row["pixels"], row["url"]}
        everything[name].append(row)
        crops[row["key"]] = sheets / (row["key"] + ".png")
        crop.save(crops[row["key"]])
    sides = defaultdict(set)
    for name, items in everything.items():
        for r in items:
            sides[r["catalog"]].add(name in ("reference", "teach"))
            fresh = r["created"] >= LATE and r["catalog"] not in known
            if name in ("confirmation", "strangers") and not fresh:
                raise ValueError("Confirmation is not fresh")
    if any(len(v) > 1 for v in sides.values()):
        raise ValueError("An observer is on both sides")
    crops = sets.Images(crops)
    hashes = {k: orientations(crops[k]) for k in crops}
    for name in EARLIER:
        images = sets.load(name)[1]
        hashes |= {f"{name}:{k}": orientations(images[k]) for k in images}
    pairs = nearest(hashes, list(crops))
    write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    print("closest", pairs[:12])
    for name, stored in SETS.items():
        mine = {r["key"]: crops.paths[r["key"]] for r in everything[name]}
        print(stored, len(mine), sets.save_photos(stored, everything[name], sets.Images(mine)))
