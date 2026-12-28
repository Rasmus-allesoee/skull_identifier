"""Turn the maps, the bone records and the borders of Natural Earth into runs/models/places.npz, the table that skullid.place reads.

With "apart" nothing that the finders of world-finds-v1 ever recorded goes in, so that their finds can be tested at the exact place. That table is only for the test.
Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/pack.py [apart]
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from length import PLACE
from PIL import Image, ImageDraw
from place import BEND, COLUMNS, EVERYWHERE, HOME, ROWS, cell, grid, mixed, smooth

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


def main(table=TABLE, without=()):
    world = list(csv.DictReader(open("src/skullid/world.csv")))
    species = sorted({r["species"] for r in world})
    at, gbif = (
        {k: i for i, k in enumerate(species)},
        json.loads((HOME / "names.json").read_text()),
    )
    maps, label = np.zeros((len(species), ROWS, COLUMNS), np.float32), {}
    for r in world:
        label[r["name"]] = at[r["species"]]
        if (HOME / "grids" / f"{r['name']}.npz").exists():
            maps[at[r["species"]]] = np.maximum(maps[at[r["species"]]], grid(r["name"]))
    for k, v in gbif.items():  # GBIF counts it under another of our names too
        if k in label and v["part_of"] in label and label[k] != label[v["part_of"]]:
            i = label[v["part_of"]]
            maps[i] = (maps[i] - maps[label[k]]).clip(0)
    ours = {v["species"]: k for k, v in gbif.items() if v["species"] and not v["part_of"]} | {
        k: k for k in gbif
    }
    taken, dots = {}, np.zeros_like(maps)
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
            if record in without:
                maps[label[k], y, x] = max(maps[label[k], y, x] - 1, 0)
            else:
                dots[label[k], y, x] += 1
    everywhere = np.isin(species, EVERYWHERE)
    unknown = (maps.sum((1, 2)) == 0) & ~everywhere
    bent = BEND["bent"](maps)
    seen, bones = smooth(bent, 75), smooth(dots, PLACE["width"])
    effort = seen.sum(0)
    keep = effort > 1.0  # squares where anybody recorded a mammal at all
    ys, xs = np.nonzero(keep)
    rows = packed(mixed(seen[:, keep].T, bones[:, keep].T, everywhere, unknown, PLACE))
    index = np.full((ROWS, COLUMNS), -1, np.int32)
    index[ys, xs] = np.arange(len(ys))
    # Squares without records borrow from the nearest one within some 700 km, so that coasts and deserts have an answer.
    from scipy.ndimage import distance_transform_edt

    gap, (ny, nx) = distance_transform_edt(~keep, return_indices=True)
    near = (gap <= 9) & ~keep
    index[near] = index[ny[near], nx[near]]
    areas, titles, words, numbers = [], [], [], []

    def area(shape, title, names, point):
        cover = drawn(shape)
        yy, xx = np.nonzero(cover)
        weight = cover[yy, xx]
        s = bent[:, yy, xx] @ weight if len(yy) else np.zeros(len(species), np.float32)
        b = dots[:, yy, xx] @ weight if len(yy) else s
        if s.sum() < 1:  # smaller than a square
            y, x = cell(*point)
            s, b = seen[:, y, x], bones[:, y, x]
        if s.sum() <= 0:
            return
        areas.append(mixed(s[None], b[None], everywhere, unknown, PLACE)[0])
        titles.append(title)
        for n in names:
            key = str(n or "").strip().casefold()
            if key and key not in ("-99", "-1") and key not in words:
                words.append(key)
                numbers.append(len(areas) - 1)

    for f in features("ne_50m_admin_0_countries"):
        p = {k.upper(): v for k, v in f["properties"].items()}
        names = [
            p.get(k)
            for k in (
                "NAME_LONG",
                "NAME",
                "NAME_EN",
                "ISO_A2_EH",
                "ISO_A3_EH",
                "ADM0_A3",
                "FORMAL_EN",
            )
        ]
        names += [
            v
            for k, v in p.items()
            if k.startswith("NAME_") and k not in ("NAME_LEN", "NAME_ALT")
        ]
        area(f["geometry"], p["NAME_LONG"], names, (p["LABEL_Y"], p["LABEL_X"]))
    countries = len(areas)
    for f in features("ne_50m_admin_1_states_provinces"):
        p = f["properties"]
        names = [
            f"{p['name']}, {p['admin']}",
            f"{p['name']}, {p['iso_a2']}",
            p["iso_3166_2"],
            p["name"],
            p.get("name_en"),
        ]
        area(
            f["geometry"], f"{p['name']}, {p['admin']}", names, (p["latitude"], p["longitude"])
        )
    towns = {}
    for f in sorted(
        features("ne_10m_populated_places_simple"), key=lambda f: -f["properties"]["pop_max"]
    ):
        p = f["properties"]
        for n in dict.fromkeys((p["name"], p["nameascii"])):
            towns.setdefault(
                (n.casefold(), p["adm0name"], p["adm1name"]), (p["latitude"], p["longitude"])
            )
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
        countries,
        "countries,",
        len(areas) - countries,
        "states,",
        len(towns),
        "towns,",
        table.stat().st_size // 10**6,
        "MB",
    )


if __name__ == "__main__":
    main(*((APART, barred()) if "apart" in sys.argv else ()))
