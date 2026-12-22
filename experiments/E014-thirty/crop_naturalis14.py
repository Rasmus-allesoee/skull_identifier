"""Reviewed Naturalis crops. Rough rectangles were read off the numbered sheets, then tightened."""

import json

from boxes14 import full, propose
from naturalis14 import OUT, chosen
from PIL import Image, ImageDraw

from skullbench.common import write
from skullbench.masks import Masker

TILE = 324  # longest side of a photograph on the sheets
HOLD = {
    11: "single specimen, from Indonesia",
    16: "half of the skull is missing",
    26: "jaw attached, palate covered",
    30: "jaw attached, palate covered",
    34: "one side of the braincase is missing",
    47: "only a jaw is photographed",
    66: "cranium in two pieces",
    67: "single specimen, from Turkey",
    70: "labelled Yucatan, outside the range of grey squirrels",
    71: "labelled Yucatan, outside the range of grey squirrels",
    **{n: "wild boar from Japan or Indonesia, not the European form" for n in range(78, 83)},
}
ROUGH = """1 40 35 127 88|2 28 32 142 100|3 54 36 174 114|4 42 38 150 105|5 42 40 180 122
6 34 35 182 130|7 20 30 136 98|8 20 34 142 110|9 36 30 164 114|10 20 32 152 116
12 130 14 212 150|13 90 0 168 130|14 136 32 256 204|15 170 44 262 194|17 156 18 278 94
18 266 138 318 172|19 10 34 146 118|20 184 26 324 110|21 130 32 242 102|22 8 4 174 100
23 32 4 202 100|24 34 6 204 108|25 18 14 200 122|26 10 54 184 162|27 36 60 150 124
28 38 14 158 82|29 30 22 142 90|30 8 52 132 136|31 46 46 158 112|32 184 150 304 222
33 44 144 166 214|34 50 92 132 144|35 44 100 128 152|36 42 98 122 146|37 36 96 126 150
38 44 96 124 148|39 50 98 134 148|40 24 106 110 158|41 46 100 100 136|42 28 26 138 98
43 28 26 158 102|44 26 30 166 118|45 36 36 158 112|46 22 34 166 126|48 20 50 124 114
49 20 54 116 114|50 22 62 124 124|51 26 70 114 124|52 46 42 194 130|53 42 36 190 130
54 42 34 198 126|55 38 36 182 126|56 20 24 122 84|57 42 0 194 104|58 86 0 254 106
59 22 2 198 110|60 18 0 196 108|61 38 4 206 112|62 18 24 164 118|63 0 4 170 118
64 18 30 156 122|65 26 4 148 92|68 112 44 218 106|69 94 34 182 88|72 110 40 244 122
73 136 198 278 290|74 152 204 302 280|75 156 222 300 316|76 126 196 255 280
77 128 198 258 282|83 100 16 214 74|84 94 30 138 114|85 92 24 130 94|86 86 32 122 98
87 44 20 82 92|88 52 60 126 98|89 40 24 74 92|90 90 24 126 94|91 44 24 80 92
92 94 22 128 88"""


def rough():
    lines = [x.split() for row in ROUGH.splitlines() for x in row.split("|")]
    return {int(n): list(map(int, box)) for n, *box in lines}


if __name__ == "__main__":
    masker, table, crops = Masker(), [], []
    boxes = rough()
    for r in chosen():
        n = int(r["key"][4:])
        if n in HOLD:
            table.append(dict(key=r["key"], status="hold", box="", note=HOLD[n]))
            continue
        im = full(r)
        k = max(im.size) / TILE
        x0, y0, x1, y1 = (round(v * k) for v in boxes[n])
        area = (max(x0, 0), max(y0, 0), min(x1, im.width), min(y1, im.height))
        inner = propose(im.crop(area), masker)
        # Tighten only when the mask still spans most of the rectangle that was read off.
        w, h = area[2] - area[0], area[3] - area[1]
        fine = inner[2] - inner[0] > 0.7 * w and inner[3] - inner[1] > 0.7 * h
        box = [area[0] + inner[0], area[1] + inner[1], area[0] + inner[2], area[1] + inner[3]]
        box = box if fine else list(area)
        table.append(dict(key=r["key"], status="keep", box=json.dumps(box), note=""))
        crops.append((r, im.crop(box)))
    write(OUT / "review-naturalis.csv", table)
    side, columns = 180, 11
    sheet = Image.new("RGB", (columns * side, -(-len(crops) // columns) * (side + 12)), "#555")
    for i, (r, im) in enumerate(crops):
        size = im.size
        im.thumbnail((side - 4, side - 4))
        x, y = i % columns * side, i // columns * (side + 12)
        sheet.paste(im, (x, y))
        ImageDraw.Draw(sheet).text((x, y + side - 2), f"{r['key'][3:]} {r['label'][:12]} {size[0]}", "yellow")
    sheet.save(OUT / "naturalis-crops.jpg", quality=85)
    print(len(crops), "kept", len(table) - len(crops), "held")
