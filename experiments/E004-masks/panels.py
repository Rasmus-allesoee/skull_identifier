"""Write native-resolution mask comparisons and a reduced jaw overview for local QA."""

import json

from audit import HERE, OUT, ROOT, SHAMS
from PIL import Image, ImageDraw


def panel():
    regions = json.loads((HERE / "regions.json").read_text())
    for name, ids in [("native", regions), ("reviewed", regions), ("controls", SHAMS)]:
        sheet = Image.new(
            "RGB", (960 if name != "controls" else 640, 230 * len(ids)), "#1b2432"
        )
        draw = ImageDraw.Draw(sheet)
        for i, k in enumerate(ids):
            prefix = ROOT if name != "controls" else ROOT.parent / "E002/warm"
            variants = ["polygon", "box"] if name != "controls" else ["sham"]
            if name == "reviewed" and "revision" in regions[k]:
                variants[0] = "revision"
            with Image.open(OUT / f"{k}-{variants[0]}-mask.png") as mask:
                x, y, u, v = mask.getbbox()
                x = max(0, min((x + u) // 2 - 158, mask.width - 316))
                y = max(0, min((y + v) // 2 - 102, mask.height - 204))
            for j, label in enumerate(["original", *variants]):
                path = prefix / f"{k}.png" if j == 0 else OUT / f"{k}-{label}.png"
                with Image.open(path) as im:
                    draw.text((320 * j + 3, i * 230 + 3), f"{k}  {label}", fill="white")
                    sheet.paste(im.crop((x, y, x + 316, y + 204)), (320 * j, i * 230 + 22))
        sheet.save(OUT / f"{name}.png")
    for filename, h in [("jaws", 780), ("extra", 520)]:
        sheet = Image.new("RGB", (960, h), "#1b2432")
        for i, k in enumerate(json.loads((HERE / (filename + ".json")).read_text())):
            x, y = 320 * (i % 3), 260 * (i // 3)
            ImageDraw.Draw(sheet).text((x, y + 3), k, fill="white")
            with Image.open(OUT / f"jaw-{k}.png") as im:
                im.thumbnail((315, 235))
                sheet.paste(im, (x, y + 20))
        sheet.save(OUT / (filename + ".png"))


if __name__ == "__main__":
    panel()
