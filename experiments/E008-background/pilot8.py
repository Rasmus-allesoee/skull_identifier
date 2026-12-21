"""Compare development masks without classifier labels or scores."""

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path("runs/E008")
HERE = Path(__file__).parent
points = json.loads((HERE / "landmarks.json").read_text())
sheet = Image.new("RGB", (1500, 6 * 215), "#444")
for i, k in enumerate(points):
    im = Image.open(f"runs/E005/{k}.png").convert("RGB")
    thumb = im.resize((298, 210))
    draw = ImageDraw.Draw(thumb)
    for category, locations in points[k].items():
        for x, y in locations:
            x, y = x * 298 / 400, y * 210 / 300
            draw.ellipse(
                (x - 3, y - 3, x + 3, y + 3),
                outline="cyan" if category == "clear" else "magenta",
            )
    sheet.paste(thumb, (0, 215 * i))
    for j, name in enumerate(["colour", "u2netp", "u2net", "lite"], 1):
        path = ROOT / "dev" / name / (k + ".png")
        if not path.exists():
            continue
        mask = Image.open(path).point(lambda p: 255 if p >= 128 else 0)
        out = Image.composite(im, Image.new("RGB", im.size, "#158099"), mask)
        sheet.paste(out.resize(thumb.size), (300 * j, 215 * i))
        for cat, locations in points[k].items():
            for x, y in locations:
                if bool(mask.getpixel((int(x * im.width / 400), int(y * im.height / 300)))) == (
                    cat == "clear"
                ):
                    print(name, k, cat, x, y)
sheet.save(ROOT / "pilot.png")
