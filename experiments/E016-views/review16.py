"""Decisions read off the crop sheets, turned into one table.

review16.py [--write]. notes.txt has one line per sheet: the page number, then parts divided by bars.
drop shows no usable skull, wrong is an animal that contradicts its name, below, above and side
correct the view, hard is oblique, damaged, dirty or partly hidden, and box redoes a crop in
percentages of the crop that was shown. Only sheets of possible tests carry hard.
"""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from leads16 import FRESH, NAMES, TAXA
from select16 import boxes, full, shown
from views16 import VIEWS

from skullbench.common import write
from skullbench.review import notes, redo

HERE = Path(__file__).resolve().parent
KEEP = ("label", "record", "photo", "role", "page", "n", "created", "chance", "view", "status")
KEEP += ("quality", "box")


def table():
    said, found = notes((HERE / "notes.txt").read_text()), boxes()
    for page, rows in shown():
        if page not in said:
            continue
        mine = said[page]
        for n, r in enumerate(rows, 1):
            if r["url"] not in found:
                continue
            status = next((k for k in ("wrong", "drop") if n in mine[k]), "keep")
            view = next((v for v in VIEWS if n in mine[v]), r["view"])
            box = found[r["url"]]
            if n in mine["box"]:
                box = redo(box, mine["box"][n], full(r).size)
            quality = ("hard" if n in mine["hard"] else "clear") if r["role"] == "test" else ""
            yield dict(r, page=page, n=n, view=view, status=status, quality=quality, box=box)


if __name__ == "__main__":
    rows = list(table())
    count = defaultdict(Counter)
    for r in rows:
        count[r["label"]][r["status"] if r["status"] != "keep" else r["view"]] += 1
    for label in (*TAXA, *NAMES, *sorted(set(count) - {*TAXA, *NAMES, *FRESH}), *FRESH):
        if label in count:
            c = count[label]
            print(f"{label:26}", *(f"{k} {c[k]:3}" for k in (*VIEWS, "drop", "wrong")))
    print(len(rows), Counter(r["status"] for r in rows), Counter(r["view"] for r in rows if r["status"] == "keep"))
    if "--write" in sys.argv:
        write(HERE / "review.csv", [{k: r[k] for k in KEEP} for r in rows])
