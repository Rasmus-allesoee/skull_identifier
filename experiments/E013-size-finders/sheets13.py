"""Contact sheets of cached thumbnails, whole observations together, for view triage."""

from pathlib import Path

from find13 import leads, thumb
from PIL import Image, ImageDraw

OUT = Path("runs/E013/triage")


def sheet(rows, path, columns=9, side=220):
    lines = -(-len(rows) // columns)
    canvas = Image.new("RGB", (columns * side, lines * (side + 14)), "#333")
    for i, r in enumerate(rows):
        x, y = i % columns * side, i // columns * (side + 14)
        if thumb(r).exists():
            with Image.open(thumb(r)) as im:
                small = im.convert("RGB")
            small.thumbnail((side - 4, side - 2))
            canvas.paste(small, (x, y))
        ink = "yellow" if r["photo"] == 0 else "white"
        ImageDraw.Draw(canvas).text((x + 2, y + side), f"{r['record'][-6:]} p{r['photo']}", ink)
    canvas.save(path, quality=88)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(leads())
    for label in sorted({r["label"] for r in rows}):
        mine = [r for r in rows if r["label"] == label]
        for n in range(0, len(mine), 54):
            sheet(mine[n : n + 54], OUT / f"{label.replace(' ', '-').lower()}-{n // 54}.jpg")
        print(label, len(mine))
