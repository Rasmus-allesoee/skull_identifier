"""Suggest crop boxes from the saliency mask and draw numbered sheets. No encoder here."""

import json
import sys

from naturalis14 import OUT, source
from PIL import Image, ImageDraw, ImageOps

from skullid.crop import Masker, propose


def full(r):
    with Image.open(source(r)) as im:
        im.draft("RGB", (2400, 2400))  # large JPEGs decode at half size or less
        im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((2400, 2400))
    return im


def sheets(rows, boxes, name, columns=6, lines=3, side=330):
    """Photographs with a tenth grid, so a box can be read off as fractions."""
    for n in range(0, len(rows), columns * lines):
        sheet = Image.new("RGB", (columns * side, lines * (side + 14)), "#333")
        for i, r in enumerate(rows[n : n + columns * lines]):
            im = full(r)
            size = im.size
            im.thumbnail((side - 6, side - 6))
            k = im.width / size[0]
            draw = ImageDraw.Draw(im)
            for t in range(1, 10):
                x, y = im.width * t // 10, im.height * t // 10
                ink = "#ff0" if t == 5 else "#686"
                draw.line([x, 0, x, im.height], fill=ink)
                draw.line([0, y, im.width, y], fill=ink)
            draw.rectangle([v * k for v in boxes[r["key"]]], outline="red", width=2)
            x, y = i % columns * side, i // columns * (side + 14)
            sheet.paste(im, (x, y))
            text = f"{r['key']} {r['label'][:16]}"
            ImageDraw.Draw(sheet).text((x + 2, y + side - 2), text, "yellow")
        sheet.save(OUT / f"{name}-{n // (columns * lines)}.jpg", quality=85)


if __name__ == "__main__":
    # boxes14.py NAME A/B proposes a share of the boxes, boxes14.py NAME draws the sheets.
    name = sys.argv[1]
    rows = json.loads((OUT / f"{name}.json").read_text())
    if sys.argv[2:]:
        part, parts = map(int, sys.argv[2].split("/"))
        masker = Masker()
        found = {r["key"]: propose(full(r), masker) for r in rows[part::parts]}
        (OUT / f"{name}-boxes-{part}.json").write_text(json.dumps(found))
    else:
        boxes = {}
        for path in OUT.glob(f"{name}-boxes-*.json"):
            boxes |= json.loads(path.read_text())
        if name == "finds":
            sheets(rows, boxes, name, columns=9, lines=6, side=220)
        else:
            sheets(rows, boxes, name)
        print(len(boxes), "boxes for", len(rows))
