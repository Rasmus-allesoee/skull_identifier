"""Unscored finder foxes from the cached E011 metadata. Thumbnails for view triage only."""

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "E011-independent"))
from probe import described, field  # noqa: E402
from triage import digest  # noqa: E402

FOX = "Vulpes vulpes"
THUMBS = Path("data/previews/e012-thumbs")
SHEETS = Path("runs/E012/triage")


def observations():
    """The 102 observations E011 never opened, without observers already in its panel."""
    seen = {r["id"]: r for r in field(FOX) + described(FOX)}
    order = sorted(seen, key=lambda k: digest(f"E011:{k}"))
    panel = json.loads(Path("runs/E011/panel.json").read_text())
    observers = {
        seen[int(r["record"])]["user"]["id"]
        for r in panel
        if r["source"] == "iNaturalist" and r["label"] == FOX
    }
    return [seen[k] for k in order[60:] if seen[k]["user"]["id"] not in observers]


def leads():
    for r in observations():
        for i, p in enumerate(r["photos"][:4]):
            if p.get("license_code") in ("cc0", "cc-by"):
                yield dict(
                    label=FOX,
                    source="iNaturalist",
                    record=str(r["id"]),
                    photo=i,
                    catalog=f"observer {r['user']['id']}",
                    created=r["created_at"][:10],
                    url=p["url"].replace("/square.", "/large."),
                    thumb=p["url"].replace("/square.", "/small."),
                    rights=p["license_code"].removeprefix("cc-"),
                    credit=p["attribution"],
                )


def path(r):
    return THUMBS / digest(r["thumb"])


def fetch(rows):
    failed = 0
    for r in rows:
        if not path(r).exists():
            cmd = ["curl", "-fsSL", "--max-time", "25", "--max-filesize", "400000", r["thumb"]]
            got = subprocess.run(cmd, capture_output=True)
            failed += bool(got.returncode)
            if not got.returncode:
                path(r).write_bytes(got.stdout)
            time.sleep(0.15)
    return failed


def sheets(rows, columns=8, lines=6, side=230):
    SHEETS.mkdir(parents=True, exist_ok=True)
    size = columns * lines
    for n in range(0, len(rows), size):
        sheet = Image.new("RGB", (columns * side, lines * (side + 14)), "#333")
        for i, r in enumerate(rows[n : n + size]):
            x, y = i % columns * side, i // columns * (side + 14)
            with Image.open(path(r)) as im:
                small = im.convert("RGB")
            small.thumbnail((side - 4, side - 2))
            sheet.paste(small, (x, y))
            name = f"{r['record'][-6:]} p{r['photo']}"
            ImageDraw.Draw(sheet).text((x + 2, y + side), name)
        sheet.save(SHEETS / f"{n // size}.jpg", quality=88)


if __name__ == "__main__":
    rows = list(leads())
    print(len(observations()), "observations", len(rows), "photographs")
    if sys.argv[1:] == ["--fetch"]:
        if len(rows) > 400:
            raise RuntimeError("Too many thumbnails")
        THUMBS.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(2) as pool:
            print("failed", sum(pool.map(fetch, (rows[::2], rows[1::2]))))
    sheets([r for r in rows if path(r).exists()])
