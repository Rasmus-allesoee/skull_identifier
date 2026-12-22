"""Decisions read off the crop sheets, turned into one table of kept and held photographs.

review15.py [--write]. Review ran in rounds, each with its own list and notes. notes-N.txt has one
block per species: drop numbers that show no usable palate, or keep the only ones that do,
wrong for an animal that contradicts its name, hard for oblique, damaged, dirty or partly hidden
skulls, and box to redo a crop, given as four percentages of the crop that was shown.
"""

import re
import sys
from collections import Counter
from pathlib import Path

from leads15 import LATE
from select15 import boxes, full, rounds

from skullbench.common import write

HERE = Path(__file__).resolve().parent
NOTHING = dict(drop=range(10**6), keep=(), wrong=(), hard=(), box={})
KINDS = ("drop", "keep", "wrong", "hard", "box")


def notes(text):
    """{species: {kind: numbers}} with boxes as {number: percentages}."""
    found, label = {}, None
    for line in text.splitlines():
        if not line.strip():
            continue
        if not line.startswith(" "):
            label = line.strip()
            found[label] = dict(drop=set(), keep=set(), wrong=set(), hard=set(), box={})
            continue
        kind, rest = line.split(maxsplit=1)
        if kind not in KINDS:
            raise ValueError("Unknown note " + kind)
        if kind == "box":
            for part in rest.split("|"):
                n, *four = map(int, part.split())
                found[label]["box"][n] = four
        else:
            for a, b in re.findall(r"(\d+)(?:-(\d+))?", rest):
                found[label][kind] |= set(range(int(a), int(b or a) + 1))
    return found


def redo(box, percent, size):
    """Cut or widen a crop by percentages of itself, inside the photograph."""
    (x0, y0, x1, y1), (a, b, c, d) = box, percent
    w, h = x1 - x0, y1 - y0
    new = [x0 + w * a / 100, y0 + h * b / 100, x0 + w * c / 100, y0 + h * d / 100]
    return [round(min(max(v, 0), size[i % 2])) for i, v in enumerate(new)]


def table(rows, boxes, said):
    """Every photograph of a reviewed species with its decision."""
    out = []
    for r in rows:
        if r["url"] not in boxes:
            continue
        # A species without a note in a round showed nothing usable.
        mine, n = said.get(r["label"], NOTHING), r["n"]
        status = "drop" if mine["keep"] and n not in mine["keep"] else "keep"
        for kind in ("drop", "wrong"):
            if n in mine[kind]:
                status = kind
        box = boxes[r["url"]]
        if n in mine["box"]:
            box = redo(box, mine["box"][n], full(r).size)
        out.append(
            dict(r, status=status, quality="hard" if n in mine["hard"] else "clear", box=box)
        )
    return out


if __name__ == "__main__":
    found = []
    for n, listed in rounds().items():
        path = HERE / f"notes-{n}.txt"
        if path.exists():
            said = notes(path.read_text())
            found += [dict(r, round=n) for r in table(listed, boxes(), said)]
    # A photograph that was not ready in one round is judged in the next.
    found = list({(r["label"], r["record"]): r for r in found}.values())
    count = Counter((r["label"], r["status"]) for r in found)
    late = Counter(r["label"] for r in found if r["status"] == "keep" and r["created"] >= LATE)
    for label in dict.fromkeys(r["label"] for r in found):
        row = {k: count[label, k] for k in ("keep", "drop", "wrong")}
        print(f"{label:26}", row, "late", late[label])
    print(Counter(r["status"] for r in found))
    if "--write" in sys.argv:
        keep = ("label", "record", "photo", "round", "n", "created", "view", "status", "quality", "box")
        write(HERE / "review.csv", [{k: r[k] for k in keep} for r in found])
