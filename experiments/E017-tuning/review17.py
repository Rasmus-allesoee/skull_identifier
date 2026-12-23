"""Crops of possible test skulls on numbered sheets, and the decisions read off them.

review17.py sheets lays out runs/E017/candidates.json with the crops made on the training machine. review17.py
table [--write] turns notes.txt into review.csv.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from leads17 import EXTRA, OUT
from select17 import COLUMNS, LINES, NEVER, sheet

from skullbench.common import digest, write
from skullbench.photos import index, read
from skullbench.review import VIEWS, notes
from skullid.species import SPECIES

HERE = Path(__file__).resolve().parent
CROPS = OUT / "test-crops"
KEEP = ("label", "record", "id", "page", "n", "created", "chance", "view", "status", "quality", "box")


def pages():
    """Candidates in a fixed order, listed names first, a sheet at a time."""
    listed = [*SPECIES, *EXTRA]
    rows = json.loads((OUT / "candidates.json").read_text())
    place = {k: i for i, k in enumerate(listed)}
    first = lambda r: (  # noqa: E731
        place.get(r["label"], 99 + (r["label"].split()[0] not in NEVER)), VIEWS.index(r["view"]), digest(r["id"])
    )  # fmt: skip
    rows.sort(key=lambda r: (first(r)[0], r["label"], *first(r)[1:]))
    have = index(CROPS)
    rows = [r for r in rows if f"crops/{r['id']}.jpg" in have]
    size = COLUMNS * LINES
    return [rows[n : n + size] for n in range(0, len(rows), size)], have


def table():
    said = notes((HERE / "notes.txt").read_text())
    for page, mine in enumerate(pages()[0]):
        if page not in said:
            continue
        for n, r in enumerate(mine, 1):
            it = said[page]
            status = next((k for k in ("wrong", "drop") if n in it[k]), "keep")
            view = next((v for v in VIEWS if n in it[v]), r["view"])
            quality = "hard" if n in it["hard"] else "clear"
            yield dict(r, page=page, n=n, view=view, status=status, quality=quality, box=it["box"].get(n, ""))


if __name__ == "__main__":
    if sys.argv[1] == "sheets":
        found, have = pages()
        for i, mine in enumerate(found):
            sheet(mine, OUT / f"test-{i}.jpg", lambda r: read(have[f"crops/{r['id']}.jpg"]))
            print(i, len(mine), dict(Counter(r["label"] for r in mine)))
    else:
        rows, count = list(table()), defaultdict(Counter)
        for r in rows:
            count[r["label"]][r["status"] if r["status"] != "keep" else r["view"]] += 1
        for k in (*SPECIES, *EXTRA):
            print(f"{k:28}", *(f"{v} {count[k][v]:3}" for v in (*VIEWS, "drop", "wrong")))
        print(len(rows), Counter(r["status"] for r in rows), Counter(r["view"] for r in rows if r["status"] == "keep"))
        if "--write" in sys.argv:
            write(HERE / "review.csv", [{k: r[k] for k in KEEP} for r in rows])
