"""Render a local paired review sheet with catalog keys and a delivery log."""

import csv
import hashlib
import io
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw

from skullaudit.report import csvout


def main():
    with Path("runs/pairs.csv").open() as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: hashlib.sha256(("E001:" + r["catalogNumber"]).encode()).hexdigest())
    sheet = Image.new("RGB", (1080, 8 * 156), "white")
    draw = ImageDraw.Draw(sheet)
    status = []
    for i, r in enumerate(rows[:24]):
        x = i % 3 * 360
        y = i // 3 * 156
        draw.text((x, y), f"{i + 1} {r['catalogNumber']} {r['species']}", fill="black")
        for j, view in enumerate(("lat", "pal")):
            url = r[view]
            if not url.startswith("https://medialib.naturalis.nl/file/id/"):
                raise ValueError(url)
            cache = Path("data/previews") / hashlib.sha256(url.encode()).hexdigest()
            cache.parent.mkdir(exist_ok=True, parents=True)
            try:
                if not cache.exists():
                    time.sleep(1)
                    raw = subprocess.check_output(
                        [
                            "curl",
                            "-fsS",
                            "--max-time",
                            "18",
                            "--max-filesize",
                            "8000000",
                            url,
                        ]
                    )
                else:
                    raw = cache.read_bytes()
                im = Image.open(io.BytesIO(raw))
                size = im.size
                im.thumbnail((178, 135))
                sheet.paste(im, (x + 180 * j, y + 18))
                if not cache.exists():
                    cache.write_bytes(raw)
                status.append([i + 1, view, *size, len(raw)])
            except (OSError, subprocess.CalledProcessError):
                status.append([i + 1, view, 0, 0, 0])
    sheet.save("runs/pairs.jpg", quality=92)
    csvout(Path("runs/delivery.csv"), ["pair", "view", "width", "height", "bytes"], status)


if __name__ == "__main__":
    main()
