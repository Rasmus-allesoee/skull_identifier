"""Numbered pages of the crops that came back, to check every one by eye.

look18.py TABLE FOLDER... writes runs/E018/look/N.jpg and order.json. Crops that already have a verdict are left out.
"""

import csv
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from shortlist18 import OUT

from skullbench.photos import index, read

ACROSS, DOWN, SIDE = 13, 9, 142

if __name__ == "__main__":
    folder, crops = OUT / "look", {}
    folder.mkdir(exist_ok=True)
    for some in sys.argv[2:]:
        crops |= index(str(OUT / some))
    done = {r["id"] for r in csv.DictReader((Path(__file__).parent / "crops-judged.csv").open())}
    rows = [r for r in csv.DictReader((OUT / sys.argv[1]).open()) if f"web/{r['id']}.jpg" in crops and r["id"] not in done]
    rows.sort(key=lambda r: (r["kind"] != "find", r["label"], r["source"], r["record"], r["view"]))
    (folder / "order.json").write_text(json.dumps([r["id"] for r in rows]))
    size = ACROSS * DOWN
    for p in range(0, len(rows), size):
        page = Image.new("RGB", (ACROSS * SIDE, DOWN * (SIDE + 11)), "white")
        draw = ImageDraw.Draw(page)
        for i, r in enumerate(rows[p : p + size]):
            im = Image.open(io.BytesIO(read(crops[f"web/{r['id']}.jpg"]))).convert("RGB")
            im.thumbnail((SIDE - 3, SIDE - 3))
            x, y = i % ACROSS * SIDE, i // ACROSS * (SIDE + 11)
            page.paste(im, (x, y + 11))
            draw.text((x + 1, y), f"{p + i} {r['label'].split()[0][:3]}.{r['label'].split()[-1][:6]} {r['view'][0]} {r['source'][:4]}", fill="black")
        page.save(folder / f"{p // size}.jpg", quality=86)
    print(len(rows), "crops")
