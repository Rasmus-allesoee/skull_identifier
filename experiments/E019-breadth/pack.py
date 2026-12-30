"""Turn the maps, the bone records and the borders of Natural Earth into runs/models/places.npz, the table that skullid.place reads.

With "apart" nothing that the finders of world-finds-v1 ever recorded goes in, so that their finds can be tested at the exact place. That table is only for the test.
Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/pack.py [apart]
"""

import csv
import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from length import PLACE
from PIL import Image, ImageDraw
from place import (
    BEND,
    COLUMNS,
    EVERYWHERE,
    HOME,
    ROWS,
    apart,
    cell,
    grid,
    mixed,
    smooth,
    together,
)

from skullid.place import TABLE, packed

EARTH = HOME / "earth"
FINE = 8  # pixels per square when borders are drawn
APART = Path("runs/E019/places-apart.npz")


def features(name):
    return json.loads((EARTH / f"{name}.geojson").read_text())["features"]


def drawn(shape):
    """Share of each square that a country or state covers."""
    size = COLUMNS * FINE, ROWS * FINE
    im = Image.new("1", size)
    d = ImageDraw.Draw(im)
    spot = lambda p: ((p[0] + 180) * size[0] / 360, (90 - p[1]) * size[1] / 180)  # noqa: E731
    parts = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
    for outer, *holes in parts:
        d.polygon([spot(p) for p in outer], fill=1, outline=1)
        for h in holes:
            d.polygon([spot(p) for p in h], fill=0)
    return np.asarray(im, np.float32).reshape(ROWS, FINE, COLUMNS, FINE).mean((1, 3))


def barred():
    """Every record of a finder in the locked test, by number and by the name that GBIF shows."""
    from more import finders

    from skullbench import sets
    from skullbench.common import digest

    test = sets.records_of("world-finds-v1")
    who, out = {r["finder"] for r in test}, {str(r["record"]) for r in test}
    names = {k for k, codes in finders().items() if codes & who}
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        if digest(r["who"])[:12] in who:
            out.add(str(r["record"]))
    for line in open(HOME / "bones.jsonl"):
        r = json.loads(line)
        if r["rightsHolder"] in names:
            out.add(r["catalogNumber"])
    return out


def lands():
    """(outline, title, names, point) of every country, how many those are, and the states behind them."""
    out = []
    for f in features("ne_50m_admin_0_countries"):
        p = {k.upper(): v for k, v in f["properties"].items()}
        names = [p.get(k) for k in ("NAME_LONG", "NAME", "NAME_EN", "ISO_A2_EH", "ISO_A3_EH", "ADM0_A3", "FORMAL_EN")]
        names += [v for k, v in p.items() if k.startswith("NAME_") and k not in ("NAME_LEN", "NAME_ALT")]
        out.append((f["geometry"], p["NAME_LONG"], names, (p["LABEL_Y"], p["LABEL_X"])))
    countries = len(out)
    for f in features("ne_50m_admin_1_states_provinces"):
        p = f["properties"]
        title = f"{p['name']}, {p['admin']}"
        names = [title, f"{p['name']}, {p['iso_a2']}", p["iso_3166_2"], p["name"], p.get("name_en")]
        out.append((f["geometry"], title, names, (p["latitude"], p["longitude"])))
    return out, countries


def main(table=TABLE, without=(), portion=60):
    """Works on a few species at a time and keeps the smoothed maps on the disk, so that thousands of them need little memory."""
    world = list(csv.DictReader(open("src/skullid/world.csv")))
    species = sorted({r["species"] for r in world})
    at, gbif = (
        {k: i for i, k in enumerate(species)},
        json.loads((HOME / "names.json").read_text()),
    )
    label, called = {}, defaultdict(list)
    for r in world:
        label[r["name"]] = at[r["species"]]
        called[at[r["species"]]].append(r["name"])
    pairs = [(label[v["part_of"]], label[k]) for k, v in gbif.items() if k in label and v["part_of"] in label]
    ours = {v["species"]: k for k, v in gbif.items() if v["species"] and not v["part_of"]} | {k: k for k in gbif}
    taken, dots, less = {}, defaultdict(Counter), defaultdict(Counter)
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        if r["where"]:
            taken[str(r["record"])] = r["label"], *r["where"]
    for line in open(HOME / "bones.jsonl"):
        r = json.loads(line)
        if r["decimalLatitude"] is not None and r["species"]:
            taken.setdefault(
                r["catalogNumber"],
                (
                    ours.get(r["species"], r["species"]),
                    r["decimalLatitude"],
                    r["decimalLongitude"],
                ),
            )
    for record, (k, lat, lon) in taken.items():
        if k in label:
            y, x = cell(lat, lon)
            (less if record in without else dots)[label[k]][int(y), int(x)] += 1
    everywhere = np.isin(species, EVERYWHERE)
    shapes, countries = lands()
    covers = []
    for shape, *_ in shapes:
        cover = drawn(shape)
        yy, xx = np.nonzero(cover)
        covers.append((yy, xx, cover[yy, xx]))
    size = len(species), ROWS, COLUMNS
    total, sums = np.zeros(len(species)), np.zeros((2, len(shapes), len(species)), np.float32)
    held = tempfile.TemporaryDirectory(dir=HOME)
    seen, bones = (np.lib.format.open_memmap(Path(held.name) / f"{n}.npy", "w+", np.float32, size) for n in ("seen", "bones"))
    for a in range(0, len(species), portion):
        some = list(range(a, min(a + portion, len(species))))
        kin = together(some, pairs)
        maps = np.zeros((len(kin), ROWS, COLUMNS), np.float32)
        for i, s in enumerate(kin):
            for name in called[s]:
                if (HOME / "grids" / f"{name}.npz").exists():
                    maps[i] = np.maximum(maps[i], grid(name))
        apart(maps, {n: i for i, s in enumerate(kin) for n in called[s]}, gbif)  # GBIF counts some under another of our names too
        maps, found = maps[: len(some)], np.zeros((len(some), ROWS, COLUMNS), np.float32)
        for i, s in enumerate(some):
            for (y, x), n in less[s].items():
                maps[i, y, x] = max(maps[i, y, x] - n, 0)
            for (y, x), n in dots[s].items():
                found[i, y, x] = n
        total[some] = maps.sum((1, 2))
        bent = BEND["bent"](maps)
        for i, (yy, xx, weight) in enumerate(covers):
            sums[0, i, some], sums[1, i, some] = bent[:, yy, xx] @ weight, found[:, yy, xx] @ weight
        seen[some], bones[some] = smooth(bent, 75), smooth(found, PLACE["width"])
    unknown = (total == 0) & ~everywhere
    effort = np.sum([seen[a : a + portion].sum(0) for a in range(0, len(species), portion)], 0)
    keep = effort > 1.0  # squares where anybody recorded a mammal at all
    ys, xs = np.nonzero(keep)
    rows = np.zeros((len(ys), len(species)), np.uint8)
    for a in range(0, len(ys), 8000):
        y, x = ys[a : a + 8000], xs[a : a + 8000]
        rows[a : a + 8000] = packed(mixed(np.array(seen[:, y, x]).T, np.array(bones[:, y, x]).T, everywhere, unknown, PLACE))
    index = np.full((ROWS, COLUMNS), -1, np.int32)
    index[ys, xs] = np.arange(len(ys))
    # Squares without records borrow from the nearest one within some 700 km, so that coasts and deserts have an answer.
    from scipy.ndimage import distance_transform_edt

    gap, (ny, nx) = distance_transform_edt(~keep, return_indices=True)
    near = (gap <= 9) & ~keep
    index[near] = index[ny[near], nx[near]]
    areas, titles, words, numbers, last = [], [], [], [], 0
    for i, (_, title, names, point) in enumerate(shapes):
        s, b = sums[:, i]
        if s.sum() < 1:  # smaller than a square
            y, x = cell(*point)
            s, b = np.array(seen[:, y, x]), np.array(bones[:, y, x])
        if s.sum() <= 0:
            continue
        last += i < countries
        areas.append(mixed(s[None], b[None], everywhere, unknown, PLACE)[0])
        titles.append(title)
        for n in names:
            key = str(n or "").strip().casefold()
            if key and key not in ("-99", "-1") and key not in words:
                words.append(key)
                numbers.append(len(areas) - 1)

    towns = {}
    for f in sorted(features("ne_10m_populated_places_simple"), key=lambda f: -f["properties"]["pop_max"]):
        p = f["properties"]
        for n in dict.fromkeys((p["name"], p["nameascii"])):
            towns.setdefault((n.casefold(), p["adm0name"], p["adm1name"]), (p["latitude"], p["longitude"]))
    settings = dict(
        power=PLACE["power"],
        floor=PLACE["floor"],
        sources="GBIF, iNaturalist research-grade records and Natural Earth, fetched on 28 December 2026",
    )
    table.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        table,
        settings=json.dumps(settings),
        names=np.array(species),
        rows=rows,
        index=index,
        areas=packed(np.array(areas)),
        area_titles=np.array(titles),
        area_names=np.array(words),
        area_rows=np.array(numbers),
        town_names=np.array([k[0] for k in towns]),
        town_in=np.array([f"{k[2]}, {k[1]}" if k[2] else k[1] for k in towns]),
        town_lat=np.array([v[0] for v in towns.values()], np.float32),
        town_lon=np.array([v[1] for v in towns.values()], np.float32),
    )
    print(
        len(species),
        "species,",
        len(ys),
        "squares,",
        last,
        "countries,",
        len(areas) - last,
        "states,",
        len(towns),
        "towns,",
        table.stat().st_size // 10**6,
        "MB",
    )


if __name__ == "__main__":
    main(*((APART, barred()) if "apart" in sys.argv else ()))
