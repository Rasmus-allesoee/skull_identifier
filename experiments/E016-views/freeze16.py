"""Divide finders, then crop and lock five sets. No encoder runs here.

freeze16.py [--write]. The unseen skulls are drawn first, in hash order, from late uploads by
finders who appear in no earlier set. A row is one photograph. skull names the animal, so its views
stay together. References get everything that is left.
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from leads16 import FRESH, LATE, NAMES, OUT, SETS, known
from museum16 import LISTED
from museum16 import file as museum_file
from PIL import Image, ImageOps
from select16 import full, shown
from views16 import VIEWS

from skullbench import sets
from skullbench.common import digest, orientations, rows, write
from skullid.species import SPECIES

HERE = Path(__file__).resolve().parent
STORED = dict(
    reference="views-references-v1",
    confirmation="views-confirmation-v1",
    teach="views-outside-v1",
    strangers="views-strangers-v1",
    museum="views-museum-v1",
)
EARLIER = ("naturalis-palatal-images-v1", *SETS)
MOST = 12  # unseen finds per species and view
MET = 3  # unseen skulls per species that also teaches another mammal
SMALLEST = 150  # pixels on the long side of a crop
WANTED = {*SPECIES, *NAMES}
LETTER = dict(reference="r", confirmation="c", teach="t", strangers="s", museum="m")


def kept():
    """{(label, record): {view: photograph}} of everything a person kept."""
    listed = {(r["label"], r["record"], str(r["photo"])): r for _, mine in shown() for r in mine}
    found = defaultdict(dict)
    for d in rows(HERE / "review.csv"):
        if d["status"] == "keep":
            r = listed[d["label"], d["record"], d["photo"]]
            r = dict(r, view=d["view"], quality=d["quality"], box=json.loads(d["box"]))
            # A corrected view may meet another photograph of the same side. The first one stays.
            found[d["label"], d["record"]].setdefault(d["view"], r)
    return found


def held():
    """Finds of earlier sets by species and view, which count when half is kept unseen."""
    return Counter(
        (r["label"], r.get("view", "below"))
        for s in SETS
        for r in sets.records_of(s)
        if r.get("kind") == "field"
    )


def divide(skulls, people, old):
    """{(label, record): side}. Finders in people can only lend references."""
    side, out = dict.fromkeys(people, "reference"), {}
    groups = defaultdict(list)
    for k, mine in skulls.items():
        groups[k[0]].append((k, mine))
    first = lambda mine: next(iter(mine.values()))  # noqa: E731
    # The rarest species choose first. Species off the list come last.
    for label in sorted(groups, key=lambda k: (k not in WANTED, len(groups[k]), k)):
        pool = sorted(groups[label], key=lambda s: digest(f"E016:{label}:{s[0][1]}"))
        free = [
            (k, m) for k, m in pool if first(m)["created"] >= LATE and first(m)["catalog"] not in side
        ]
        size = Counter(v for _, m in pool for v in m)
        goal = {v: min(MOST, (size[v] + old[label, v]) // 2) for v in VIEWS}
        have = Counter()
        for _, m in pool:
            if side.get(first(m)["catalog"]) == "confirmation" and first(m)["created"] >= LATE:
                have.update(list(m))
        taken = 0
        for _, m in free:
            if label in WANTED:
                take = any(have[v] < goal[v] for v in m)
            else:
                take = label in FRESH or taken < min(MET, len(free) // 2)
            if take:
                side[first(m)["catalog"]], taken = "confirmation", taken + 1
                have.update(list(m))
        for k, m in pool:
            where = side.setdefault(first(m)["catalog"], "reference")
            if where == "confirmation" and first(m)["created"] < LATE:
                where = "reserve"
            if label in FRESH and where == "reference":
                where = "reserve"  # these genera must never teach
            if label not in WANTED and where != "reserve":
                where = dict(reference="teach", confirmation="strangers")[where]
            out[k] = where
    return out


def museums():
    """Naturalis from the side and the picks from small museums, as photographs with a box."""
    listed, boxes = json.loads(LISTED.read_text()), json.loads((HERE / "museum-boxes.json").read_text())
    with (HERE / "museum-picks.csv").open() as f:
        picks = {(d["label"], d["record"], d["photo"]): d["view"] for d in csv.DictReader(f)}
    bad = {tuple(d.split("|")) for d in json.loads((HERE / "museum-held.json").read_text())}
    taken = {
        (r["label"], str(r["record"])) for s in SETS for r in sets.records_of(s) if r.get("kind") == "collection"
    }
    for r in listed:
        view = r.pop("seen", None) or picks.get((r["label"], r["record"], str(r["photo"])))
        if view and r["url"] in boxes and (r["catalog"], view) not in bad:
            # The palate of a museum skull that already sits in a set stays there.
            if not (view == "below" and (r["label"], r["record"]) in taken):
                yield dict(r, view=view, quality="clear", box=boxes[r["url"]])


def opened(r):
    if r["kind"] == "field":
        return full(r)
    with Image.open(museum_file(r)) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def bits(h):
    return np.frombuffer(h.to_bytes(32, "big"), np.uint8)


def nearest(hashes, fresh, most=80):
    """Closest pairs among all photographs that touch a new one, by reflected difference hash."""
    names = list(hashes)
    plain, where = np.stack([bits(hashes[k][0]) for k in names]), {k: i for i, k in enumerate(names)}
    pairs = {}
    for k in fresh:
        for turned in hashes[k]:
            gap = np.bitwise_count(plain ^ bits(turned)).sum(1).astype(int)
            gap[where[k]] = 999
            for i in np.argsort(gap)[:2]:
                pair = tuple(sorted((k, names[i])))
                pairs[pair] = min(pairs.get(pair, 999), int(gap[i]))
    return sorted((d, a, b) for (a, b), d in pairs.items())[:most]


if __name__ == "__main__":
    skulls, people = kept(), known()[1]
    old = held()
    half = divide(skulls, people, old)
    count = defaultdict(Counter)
    for k, m in skulls.items():
        for v in m:
            count[k[0]][half[k], v] += 1
    parts = ("reference", "confirmation", "teach", "strangers", "reserve")
    for label in (*sorted(WANTED), *sorted(set(count) - WANTED - set(FRESH)), *FRESH):
        shown = [f"{p[:4]} " + "/".join(str(count[label][p, v]) for v in VIEWS) for p in parts
                 if any(count[label][p, v] for v in VIEWS)]  # fmt: skip
        print(f"{label:26}", *shown, "old", old[label, "below"])
    total = Counter((half[k], v) for k, m in skulls.items() for v in m)
    print({" ".join(k): n for k, n in sorted(total.items())})
    if "--write" not in sys.argv:
        sys.exit()

    earlier = [r for s in EARLIER for r in sets.records_of(s)]
    used = {r[f] for r in earlier for f in ("pixels", "url") if r.get(f)}
    todo = [(half[k], r) for k, m in skulls.items() for r in m.values() if half[k] != "reserve"]
    todo += [("museum", r) for r in museums()]
    everything, crops, sheets = defaultdict(list), {}, OUT / "crops"
    sheets.mkdir(exist_ok=True)
    numbers = {}
    order = lambda x: (x[0], x[1]["label"], x[1]["catalog"], x[1]["record"], VIEWS.index(x[1]["view"]))  # noqa: E731
    for name, r in sorted(todo, key=order):
        crop = opened(r).crop(r["box"])
        if max(crop.size) < SMALLEST:
            print("too small", r["label"], r["record"], r["view"], crop.size)
            continue
        crop.thumbnail((1200, 1200))
        animal = name, r["label"], r["record"] if r["kind"] == "field" else r["catalog"]
        numbers.setdefault(animal, sum(k[0] == name for k in numbers) + 1)
        row = {k: v for k, v in r.items() if k not in ("known", "role", "chance", "thumb", "seen")}
        row |= dict(key=f"16-{LETTER[name]}{numbers[animal]:04}{r['view'][0]}", pixels=digest(crop.tobytes()))
        row.setdefault("collection", "iNaturalist")
        if {row["pixels"], row["url"]} & used:
            print("duplicate", r["label"], r["record"], r["view"])
            continue
        used |= {row["pixels"], row["url"]}
        everything[name].append(row)
        crops[row["key"]] = sheets / (row["key"] + ".png")
        crop.save(crops[row["key"]])
    sides = defaultdict(set)
    for name, items in everything.items():
        for r in items:
            sides[r["catalog"]].add(name in ("reference", "teach", "museum"))
            if name in ("confirmation", "strangers"):
                if r["created"] < LATE or r["catalog"] in people:
                    raise ValueError("Confirmation is not fresh")
    if any(len(v) > 1 for v in sides.values()):
        raise ValueError("A finder is on both sides")
    taught = {r["label"].split()[0] for r in earlier} | {r["label"].split()[0] for r in everything["teach"]}
    if taught & {k.split()[0] for k in FRESH}:
        raise ValueError("A new genus is not new")
    crops = sets.Images(crops)
    hashes = {k: orientations(crops[k]) for k in crops}
    for name in EARLIER:
        images = sets.load(name)[1]
        hashes |= {f"{name}:{k}": orientations(images[k]) for k in images}
    pairs = nearest(hashes, list(crops))
    write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    print("closest", pairs[:25])
    for name, stored in STORED.items():
        mine = {r["key"]: crops.paths[r["key"]] for r in everything[name]}
        print(stored, len(mine), sets.save_photos(stored, everything[name], sets.Images(mine)))
