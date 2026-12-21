"""Lock cached specimens and render local views without gate outputs."""

import csv
import hashlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E005")
sys.path.insert(0, str(HERE.parent / "E002-crops"))
from crop import crop  # noqa: E402


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def select():
    old = [r for n in (2, 3) for r in rows(Path(f"runs/E00{n}/manifest.csv"))]
    used = {r["catalog"] for r in old}
    seen = {r["sha256"] for r in old}
    selected = set((HERE / "urls.sha256").read_text().split())
    for r in rows(Path("runs/pairs.csv")):
        if r["catalogNumber"] in used:
            continue
        path = Path("data/previews") / sha(r["pal"].encode())
        if path.name in selected:
            digest = sha(path.read_bytes())
            if digest in seen:
                raise ValueError("Duplicate file")
            seen.add(digest)
            yield r["catalogNumber"], path, digest


def locked():
    records = list(select())
    if sha(repr(records).encode()) != (HERE / "panel.sha256").read_text().strip():
        raise ValueError("Cached panel changed")
    return records


def render():
    OUT.mkdir(exist_ok=True, parents=True)
    for i, (_, path, _) in enumerate(locked()):
        if i % 6 == 0:
            sheet = Image.new("RGB", (1440, 760), "#333333")
        with Image.open(path) as im:
            x, y = i % 3 * 480, i % 6 // 3 * 380
            sheet.paste(im.resize((480, 360)), (x, y))
            ImageDraw.Draw(sheet).text((x, y + 361), f"{i + 1:02}", fill="white")
            box = crop(im, True)
            if box:
                im.crop(box).save(OUT / f"{i + 1:02}.png")
            else:
                (OUT / f"{i + 1:02}.png").unlink(missing_ok=True)
        sheet.save(OUT / f"sheet{i // 6}.jpg", quality=92)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fingerprint"]:
        print(sha(repr(list(select())).encode()))
    else:
        render()
