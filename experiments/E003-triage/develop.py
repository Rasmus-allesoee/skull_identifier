"""Measure rule behavior on previously reviewed E002 crops only."""

import csv
from pathlib import Path

from gate import accept, features, flags
from PIL import Image


def main():
    with Path("results/E002/views.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["method"] == "warm"]
    for r in rows:
        key = r["id"]
        values = None
        if r["predicted"] == "1":
            with Image.open(f"runs/E002/warm/{key}.png") as im:
                values = features(im)
        r["pixel"] = not flags(values)
        r["conservative"] = accept(key[-1], values)
        print(key, r["usable"], r["text"], flags(values))
    for method in ("pixel", "conservative"):
        print(
            method,
            "unsafe",
            sum(r[method] and r["usable"] == "0" for r in rows),
            "lost",
            sum(not r[method] and r["usable"] == "1" for r in rows),
        )


if __name__ == "__main__":
    main()
