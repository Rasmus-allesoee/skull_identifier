"""Fetch where every mammal the encoders know was recorded, from GBIF's open interfaces. Counts and places only, no photographs.

maps.py names   looks up each name in GBIF's register
maps.py more    adds the names that only 3D skulls and museum pictures can teach, those that are there stay as they are
maps.py worlds [YEAR]  one grid of the world per species and one of all mammals, half a degree fine, records since 1970 without fossils and tracked animals
maps.py bones   every checked mammal record of iNaturalist in GBIF that is marked as bone, with place and picture addresses

Everything lands in runs/E019/place. A second start goes on where the first one stopped.
"""

import csv
import json
import struct
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

from skullbench.photos import AGENT, Gate, patience

OUT = Path("runs/E019/place")
MAP = "https://api.gbif.org/v2/map/occurrence/density/0/{x}/0.mvt"
SEEN = (
    "HUMAN_OBSERVATION",
    "OBSERVATION",
    "OCCURRENCE",
    "PRESERVED_SPECIMEN",
    "MATERIAL_SAMPLE",
)
INATURALIST, MAMMALS = "50c9509d-22c7-4a22-a47d-8c48425ef4a7", 359
# Names that GBIF files under an older one. A species split off lately gets the map of the one it came from.
OLDER = {
    "Neogale vison": "Neovison vison", "Neogale frenata": "Mustela frenata", "Dasypus mexicanus": "Dasypus novemcinctus", "Dasypus fenestratus": "Dasypus novemcinctus",
    "Megascapheus bottae": "Thomomys bottae", "Megascapheus bulbivorus": "Thomomys bulbivorus", "Megascapheus fulvus": "Thomomys bottae",
    "Megascapheus laticeps": "Thomomys bottae", "Megascapheus townsendii": "Thomomys townsendii", "Otospermophilus douglasii": "Otospermophilus beecheyi",
    "Lupulella mesomelas": "Canis mesomelas", "Subulo gouazoubira": "Mazama gouazoubira", "Nyctereutes viverrinus": "Nyctereutes procyonoides",
    "Glaucomys oregonensis": "Glaucomys sabrinus", "Hylomys macarong": "Hylomys suillus", "Hylomys maxi": "Hylomys suillus", "Hylomys vorax": "Hylomys suillus",
    "Tlacuatzin insularis": "Tlacuatzin canescens", "Myotis moratellii": "Myotis nigricans", "Rhinolophus hirsutus": "Rhinolophus macrotis",
    "Antechinus mimetes": "Antechinus swainsonii", "Eothenomys colurnus": "Eothenomys melanogaster", "Mazama rufa": "Mazama americana", "Melogale subaurantiaca": "Melogale moschata",
    "Odocoileus pandora": "Mazama pandora", "Scapanus occultus": "Scapanus latimanus", "Sciurus nebouxii": "Sciurus stramineus",
}  # fmt: skip
gate = Gate(0.12)


def get(url, **params):
    for n in range(6):
        gate()
        try:
            r = requests.get(url, params=params, timeout=60, headers={"User-Agent": AGENT})
        except requests.RequestException:
            time.sleep(5 * (n + 1))
            continue
        if r.status_code in (200, 204):
            return r
        if r.status_code in (429, 503):
            gate.shut(patience(r))
        else:
            time.sleep(3 * (n + 1))
    raise SystemExit(f"{url} answered {r.status_code}")


def fields(data):
    """Numbered fields of a protobuf message. Numbers as int, everything else as bytes."""
    i, n = 0, len(data)

    def number():
        nonlocal i
        shift = value = 0
        while True:
            b = data[i]
            i += 1
            value |= (b & 127) << shift
            if b < 128:
                return value
            shift += 7

    while i < n:
        key = number()
        kind = key & 7
        if kind == 0:
            yield key >> 3, number()
        elif kind == 2:
            size = number()
            yield key >> 3, data[i : i + size]
            i += size
        else:
            size = 8 if kind == 1 else 4
            yield key >> 3, struct.unpack("<q" if size == 8 else "<i", data[i : i + size])[0]
            i += size


def numbers(data):
    value = shift = 0
    for b in data:
        value |= (b & 127) << shift
        if b < 128:
            yield value
            value = shift = 0
        else:
            shift += 7


def points(tile):
    """(x, y, records) of every dot of a map tile of 512 by 512."""
    for number, layer in fields(tile):
        if number != 3:
            continue
        keys, values, dots, extent = [], [], [], 4096
        for n, v in fields(layer):
            if n == 2:
                dots.append(v)
            elif n == 3:
                keys.append(v.decode())
            elif n == 4:
                values.append(next((w for _, w in fields(v)), 0))
            elif n == 5:
                extent = v
        at = keys.index("total") if "total" in keys else None
        for d in dots:
            f = dict(fields(d))
            tags, shape = list(numbers(f[2])), list(numbers(f[4]))
            x, y = ((v >> 1) ^ -(v & 1) for v in shape[1:3])
            pairs = zip(tags[::2], tags[1::2], strict=True)
            count = next((values[b] for a, b in pairs if a == at), None)
            if count is None:
                count = sum(v for v in (values[b] for b in tags[1::2]) if isinstance(v, int))
            yield 512 * x / extent, 512 * y / extent, int(count)


def world(key, until=2026):
    """Records per cell, 512 rows from north to south and 1024 columns from the date line eastwards."""
    grid = np.zeros((512, 1024), np.int64)
    for half in (0, 1):
        r = get(
            MAP.format(x=half),
            srs="EPSG:4326",
            taxonKey=key,
            year=f"1970,{until}",
            basisOfRecord=SEEN,
        )
        for x, y, n in points(r.content) if r.content else ():
            if 0 <= x < 512 and 0 <= y < 512:
                grid[int(y), 512 * half + int(x)] += n
    return grid


FIELDS = ("usageKey", "acceptedUsageKey", "speciesKey", "species", "matchType", "status", "order", "family", "classKey")


def matched(*names):
    """GBIF's entry for the first of these names that it knows as a mammal species."""
    found = {}
    for name in names:
        for asked in (dict(name=name, **{"class": "Mammalia"}), dict(name=name)):
            found = get("https://api.gbif.org/v1/species/match", **asked).json()
            if found.get("classKey") == MAMMALS and found.get("speciesKey") and found.get("matchType") != "HIGHERRANK":
                return {f: found.get(f) for f in FIELDS} | dict(asked=name)
    return {f: found.get(f) for f in FIELDS} | dict(asked=None, speciesKey=None)


def more():
    out = json.loads((OUT / "names.json").read_text())
    given = {}
    # families.csv holds every name that the final training may teach, under the name that twins.csv settled
    for path in ("results/E019/scan-names.csv", "results/E019/museum-names.csv", "runs/E019/upload/types/types.csv", "runs/E019/upload/final/families.csv"):
        for r in csv.DictReader(open(path)):
            if r["label"] and not (out.get(r["label"]) or {}).get("key"):
                given.setdefault(r["label"], Counter())[" ".join(r.get("given", r["label"]).split()[:2])] += 1
    today = {r["name"]: r["label"] for r in csv.DictReader(open("runs/E019/upload/final/twins.csv"))}
    for old, label in today.items():
        if label in given:
            given[label][old] += 1
    with ThreadPoolExecutor(4) as pool:
        new = dict(zip(given, pool.map(lambda k: matched(k, *(g for g, _ in given[k].most_common(4) if g != k), *([OLDER[k]] if k in OLDER else [])), given), strict=True))
    accepted = {v["species"] for v in (*out.values(), *new.values())} & {*out, *new}
    for k, v in new.items():
        same = today.get(v["species"]) == k  # GBIF still files this animal under the name it had before
        part = v["speciesKey"] and v["species"] in accepted and v["species"] != k and not same
        own = v["acceptedUsageKey"] if v["acceptedUsageKey"] and v["acceptedUsageKey"] != v["speciesKey"] else v["usageKey"]
        v["key"], v["part_of"] = own if part else v["speciesKey"], v["species"] if part else None
    (OUT / "names.json").write_text(json.dumps(out | new, indent=1))
    print(len(new), "new names,", sum(v["key"] is None for v in new.values()), "unknown to GBIF", [k for k, v in new.items() if v["key"] is None])
    print("part of another", {k: v["part_of"] for k, v in new.items() if v["part_of"]})
    print("under an older name", sum(v["asked"] not in (None, k) for k, v in new.items()))


def names():
    known = set()
    for run in (
        "colour",
        "colour-final/final",
    ):  # the development run and the one that is shipped
        known |= {
            r["label"]
            for r in json.loads(Path(f"runs/E018/{run}/names.json").read_text())["rows"]
        }
    count = Counter(r["label"] for r in csv.DictReader(open("runs/E019/upload/more/more.csv")))
    known = sorted(
        known | {k for k, n in count.items() if n >= 2}
    )  # and the finds that had been left out

    def one(k):
        found = {}
        name = OLDER.get(k, k)
        for asked in (dict(name=name, **{"class": "Mammalia"}), dict(name=name)):
            found = get("https://api.gbif.org/v1/species/match", **asked).json()
            if found.get("classKey") == MAMMALS and found.get("speciesKey"):
                break
        return k, {
            f: found.get(f)
            for f in (
                "usageKey",
                "acceptedUsageKey",
                "speciesKey",
                "species",
                "matchType",
                "status",
                "order",
                "family",
                "classKey",
            )
        }

    with ThreadPoolExecutor(4) as pool:
        out = dict(pool.map(one, known))
    accepted = {v["species"] for v in out.values()} & set(out)
    for (
        k,
        v,
    ) in (
        out.items()
    ):  # a species that GBIF sees as part of another of ours has a map of its own
        part = v["species"] in accepted and v["species"] != k and k not in OLDER
        v["key"] = (
            (
                v["acceptedUsageKey"]
                if v["acceptedUsageKey"] != v["speciesKey"]
                else v["usageKey"]
            )
            if part
            else v["speciesKey"]
        )
        v["part_of"] = v["species"] if part else None
    (OUT / "names.json").write_text(json.dumps(out, indent=1))
    odd = {k: v for k, v in out.items() if v["species"] != k}
    print(len(out), "names,", len(odd), "filed under another name", odd)


def worlds(until=2026):
    known = json.loads((OUT / "names.json").read_text())
    todo = {k: v["key"] for k, v in known.items() if v["key"]} | {"Mammalia": MAMMALS}
    folder = OUT / ("grids" if int(until) == 2026 else f"grids-{until}")
    folder.mkdir(exist_ok=True)

    def one(item):
        name, key = item
        path = folder / f"{name}.npz"
        if not path.exists():
            grid = world(key, until)
            y, x = np.nonzero(grid)
            np.savez_compressed(path, y=y.astype(np.int16), x=x.astype(np.int16), n=grid[y, x])
        return name

    start = time.time()
    with ThreadPoolExecutor(4) as pool:
        for i, _ in enumerate(pool.map(one, todo.items()), 1):
            if i % 100 == 0 or i == len(todo):
                print(i, "of", len(todo), round(time.time() - start), "s", flush=True)


def bones():
    keep = (
        "species",
        "genus",
        "decimalLatitude",
        "decimalLongitude",
        "catalogNumber",
        "rightsHolder",
        "eventDate",
        "countryCode",
        "stateProvince",
        "taxonRank",
        "issues",
        "occurrenceRemarks",
        "coordinateUncertaintyInMeters",
    )
    asked = dict(datasetKey=INATURALIST, classKey=MAMMALS, q="bone")
    url = "https://api.gbif.org/v1/occurrence/search"

    def month(when):
        """Everything of one month. Lists stay short, since GBIF is slow far down a long one."""
        out, offset = [], 0
        while True:
            r = get(url, **asked, **when, limit=300, offset=offset).json()
            for x in r["results"]:
                if '"bone"' in str(x.get("dynamicProperties")):
                    photos = [
                        m.get("identifier")
                        for m in x.get("media", [])
                        if m.get("type") == "StillImage"
                    ]
                    out.append({k: x.get(k) for k in keep} | dict(photos=photos))
            offset += 300
            if r["endOfRecords"]:
                return out

    when = [dict(year=y, month=m) for y in range(2026, 2007, -1) for m in range(1, 13)] + [
        dict(year="1900,2007")
    ]
    seen, start = {}, time.time()
    with ThreadPoolExecutor(4) as pool:
        for i, some in enumerate(pool.map(month, when), 1):
            seen |= {x["catalogNumber"]: x for x in some}
            if i % 40 == 0:
                print(
                    i, "of", len(when), len(seen), round(time.time() - start), "s", flush=True
                )
    first = get(url, **asked, limit=0).json()["count"]
    with open(OUT / "bones.jsonl", "w") as f:
        f.writelines(json.dumps(x) + "\n" for x in seen.values())
    print(first, "records asked for,", len(seen), "kept with a bone mark")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    dict(names=names, more=more, worlds=worlds, bones=bones)[sys.argv[1]](*sys.argv[2:])
