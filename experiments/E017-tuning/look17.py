"""Draw a random sample of the crops of one source for judging by eye.

look17.py finds [N] fetches small copies of photographs by finders and draws the box that was cut from them.
look17.py museum [N] shows the crops themselves, since everything around the cranium is painted over.
"""

import csv
import io
import json
import sys
from pathlib import Path

from leads17 import OUT
from PIL import Image

from skullbench.common import rows
from skullbench.look import sample, sheet
from skullbench.photos import fetch, index, read
from skullid.species import SPECIES

HERE = OUT / "look"


def finds(n):
    table = {Path(r["name"]).stem: r for r in rows(OUT / "upload/teach/teach.csv") if r["world"] == "finds" and r["reviewed"] == "0"}
    boxes = {r["id"]: r for p in sorted((OUT / "boxes").glob("finds-*.csv")) for r in csv.DictReader(p.open())}
    place = {r["id"]: r for r in rows(OUT / "upload/finds/finds-picks.csv")}
    listed = [dict(id=i) for i, r in table.items() if r["label"] in SPECIES and i in boxes]
    others = [dict(id=i) for i, r in table.items() if r["label"] not in SPECIES and i in boxes]
    print(len(table), "teach", len(listed), "listed", len(others), "others with a box")
    some = [place[r["id"]] for r in sample(listed, n * 2 // 3) + sample(others, n - n * 2 // 3)]
    out = []
    for r, data in fetch(some, "small", threads=8):
        if data is None:
            continue
        im = Image.open(io.BytesIO(data))
        b = boxes[r["id"]]
        scale = im.width / int(b["width"])
        out.append((dict(id=r["id"], label=table[r["id"]]["label"], view=table[r["id"]]["view"]), im, [int(b[k]) * scale for k in ("x0", "y0", "x1", "y1")]))
    return out


def museum(n):
    table = {r["id"]: r for r in rows(OUT / "upload/museum/museum.csv")}
    where = {k: v for k, v in index(OUT / "museum-crops").items() if k.startswith("museum/")}
    out = []
    for r in sample([dict(id=Path(k).stem, name=k) for k in where], n):
        im = Image.open(io.BytesIO(read(where[r["name"]])))
        out.append((dict(id=r["id"], label=table[r["id"]]["label"], view=table[r["id"]]["view"]), im, [0, 0, 0, 0]))
    return out


if __name__ == "__main__":
    source, n = sys.argv[1], int(sys.argv[2]) if sys.argv[2:] else 192
    HERE.mkdir(parents=True, exist_ok=True)
    found = dict(finds=finds, museum=museum)[source](n)
    page, across, side = (48, 8, 230) if source == "finds" else (96, 12, 150)
    for k in range(0, len(found), page):
        sheet([(im, box) for _, im, box in found[k : k + page]], across, side).save(HERE / f"{source}-{k // page}.jpg", quality=88)
    (HERE / f"{source}.json").write_text(json.dumps([r for r, _, _ in found]))
    print(len(found), "drawn")
