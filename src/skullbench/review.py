"""Read decisions noted while looking at numbered sheets of crops.

One line per sheet, the page number and then parts divided by bars. drop shows no usable skull, wrong is an animal that
contradicts its name, below, above and side correct the view, hard is oblique, damaged, dirty or partly hidden,
and box redoes a crop in percentages of the crop that was shown.
"""

import re

VIEWS = ("below", "above", "side")
KINDS = ("drop", "wrong", "hard", *VIEWS)


def numbers(text):
    found = set()
    for a, b in re.findall(r"(\d+)(?:-(\d+))?", text):
        found |= set(range(int(a), int(b or a) + 1))
    return found


def notes(text):
    """{page: {kind: numbers}} with boxes as {number: four percentages}."""
    found = {}
    for line in filter(str.strip, text.splitlines()):
        page, *parts = (p.strip() for p in line.split("|"))
        mine = {k: set() for k in KINDS} | dict(box={})
        for part in filter(None, parts):
            kind, rest = part.split(maxsplit=1)
            if kind == "box":
                n, *four = map(int, rest.split())
                mine["box"][n] = four
            elif kind in KINDS:
                mine[kind] |= numbers(rest)
            else:
                raise ValueError("Unknown note " + kind)
        if int(page) in found:
            raise ValueError("Page noted twice " + page)
        found[int(page)] = mine
    return found


def redo(box, percent, size):
    """Cut or widen a crop by percentages of itself, inside the photograph."""
    (x0, y0, x1, y1), (a, b, c, d) = box, percent
    w, h = x1 - x0, y1 - y0
    new = [x0 + w * a / 100, y0 + h * b / 100, x0 + w * c / 100, y0 + h * d / 100]
    limit = [size[0], size[1]] * 2
    return [int(min(max(v, 0), m)) for v, m in zip(new, limit, strict=True)]
