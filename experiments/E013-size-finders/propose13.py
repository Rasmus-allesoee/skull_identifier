"""Suggest crop boxes from the saliency mask and draw them for review. No encoder runs here."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from select13 import OUT, chosen, source

from skullbench.common import rows, write
from skullbench.masks import Masker

HERE = Path(__file__).resolve().parent
BOXES = OUT / "proposed.csv"
MARGIN = 0.06


def full(r):
    with Image.open(source(r)) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def propose(im, masker):
    small = im.copy()
    small.thumbnail((1200, 1200))
    ys, xs = np.nonzero(np.asarray(masker(small)) >= 128)
    if len(xs) < 50:
        return [0, 0, *im.size]
    scale = im.width / small.width
    x0, x1 = np.percentile(xs, [0.5, 99.5]) * scale
    y0, y1 = np.percentile(ys, [0.5, 99.5]) * scale
    pad = MARGIN * max(x1 - x0, y1 - y0)
    box = (max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height))
    return [int(v) for v in box]


def sheets(picks, boxes, name, columns=5, lines=3, side=400):
    """Photographs with a tenth grid, so a box can be read off as fractions."""
    for n in range(0, len(picks), columns * lines):
        sheet = Image.new("RGB", (columns * side, lines * (side + 14)), "#333")
        for i, r in enumerate(picks[n : n + columns * lines]):
            im = full(r)
            small = im.copy()
            small.thumbnail((side - 6, side - 6))
            k = small.width / im.width
            draw = ImageDraw.Draw(small)
            for t in range(1, 10):
                x, y = small.width * t // 10, small.height * t // 10
                ink = "#ff0" if t == 5 else "#8a8"
                draw.line([x, 0, x, small.height], fill=ink)
                draw.line([0, y, small.width, y], fill=ink)
            draw.rectangle([v * k for v in boxes[r["key"]]], outline="red", width=2)
            x, y = i % columns * side, i // columns * (side + 14)
            sheet.paste(small, (x, y))
            text = f"{r['key']} {r['label'][:10]} {im.width}x{im.height}"
            ImageDraw.Draw(sheet).text((x + 2, y + side - 2), text, "yellow")
        sheet.save(OUT / f"{name}-{n // (columns * lines)}.jpg", quality=85)


if __name__ == "__main__":
    picks = chosen()
    if not BOXES.exists():
        masker = Masker()
        found = [dict(key=r["key"], box=json.dumps(propose(full(r), masker))) for r in picks]
        write(BOXES, found)
    boxes = {r["key"]: json.loads(r["box"]) for r in rows(BOXES)}
    if "--sheets" in sys.argv:
        sheets(picks, boxes, "boxes")
    print(len(boxes), "boxes")
