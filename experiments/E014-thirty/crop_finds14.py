"""Reviewed finder crops. Suggested boxes stand unless a rectangle read off the sheet replaces them.

crop_finds14.py draws the crops for a second look, before the halves are divided.
"""

import json

from boxes14 import full
from finds14 import chosen
from naturalis14 import OUT
from PIL import Image, ImageDraw

TILE = 214  # longest side of a photograph on the finder sheets
FIXED = """12 34 8 160 208|16 34 28 190 124|23 4 8 208 134|31 4 0 130 212|59 40 18 152 126
62 26 14 142 190|70 30 10 118 190|88 20 0 160 140|90 24 18 112 200|94 22 50 110 214
99 70 30 140 128|105 0 112 136 190|118 92 80 132 148|120 36 48 90 152|132 4 60 90 196
136 8 56 140 134|137 36 30 118 160|149 44 36 150 104|151 14 30 100 162|164 66 30 196 114
167 36 38 114 172|173 36 52 84 152|176 50 36 132 164|178 36 0 182 132|190 44 78 128 188
196 34 30 132 196|203 18 4 110 156|206 64 34 196 124|209 24 34 176 140|210 62 44 156 176
211 62 38 142 160|218 14 4 104 172|221 44 14 122 170|236 54 44 122 162|237 34 16 192 138
249 8 34 186 134|271 2 26 190 132|274 18 16 120 194|275 24 20 200 116|289 16 16 206 116
295 42 24 132 204|297 32 16 114 190|306 20 6 194 92|308 30 10 120 184|310 22 34 134 192
313 4 38 168 120|317 18 42 182 136|318 10 26 214 168|323 18 34 112 170|333 40 34 180 124
341 84 26 158 150|375 60 54 124 158|379 22 62 90 213|380 82 44 124 126|393 14 42 102 176
401 18 2 206 146|408 34 28 138 206|435 30 6 110 184|436 6 6 114 196|439 44 24 130 174"""


def boxes():
    found = {}
    for path in OUT.glob("finds-boxes-*.json"):
        found |= json.loads(path.read_text())
    return found


def fixed():
    lines = [x.split() for row in FIXED.splitlines() for x in row.split("|")]
    return {int(n): list(map(int, box)) for n, *box in lines}


def box_of(r, im, suggested, by_hand):
    n = int(r["key"][4:])
    if n not in by_hand:
        return suggested[r["key"]]
    k = max(im.size) / TILE
    x0, y0, x1, y1 = (round(v * k) for v in by_hand[n])
    return [max(x0, 0), max(y0, 0), min(x1, im.width), min(y1, im.height)]


if __name__ == "__main__":
    suggested, by_hand, rows = boxes(), fixed(), chosen()
    side, columns, lines = 180, 11, 8
    for n in range(0, len(rows), columns * lines):
        sheet = Image.new("RGB", (columns * side, lines * (side + 12)), "#555")
        for i, r in enumerate(rows[n : n + columns * lines]):
            im = full(r)
            crop = im.crop(box_of(r, im, suggested, by_hand))
            size = crop.size
            crop.thumbnail((side - 4, side - 4))
            x, y = i % columns * side, i // columns * (side + 12)
            sheet.paste(crop, (x, y))
            text = f"{r['key'][4:]} {r['label'][:14]} {max(size)}"
            ImageDraw.Draw(sheet).text((x, y + side - 2), text, "yellow")
        sheet.save(OUT / f"finds-crops-{n // (columns * lines)}.jpg", quality=85)
