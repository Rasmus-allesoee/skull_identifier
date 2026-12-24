"""The owner's skulls as a private test, never a reference. Images and lengths stay in runs/.

Cut-outs on black come from own16.py prepare, the measured lengths from E014. Only species and answers are published.
"""

import json
from pathlib import Path

from PIL import Image

from skullid.identify import answer
from skullid.species import SPECIES, family

PHOTOS = Path("runs/E016/own")
RECORDS = Path("runs/E014/own/records.json")
VIEWS = (
    ("below",), ("above",), ("side",),
    ("below", "above"), ("below", "side"), ("above", "side"), ("below", "above", "side"),
)  # fmt: skip


def vectors(identifier):
    """{skull: {side: vector}} for every cut-out that is there."""
    out = {}
    for path in sorted(PHOTOS.glob("*.png")):
        skull, _, side = path.stem.rpartition("-")
        with Image.open(path) as im:
            out.setdefault(skull, {})[side] = identifier.vector(im.convert("RGB"))
    return out


def score(arm, fitted, settings, seen):
    """One row per skull, set of views and length, for one model."""
    table = []
    for r in json.loads(RECORDS.read_text()):
        mine, truth = seen[r["key"]], r["label"]
        for views in VIEWS:
            if not all(v in mine for v in views):
                continue
            for length in ("none", "exact"):
                mm = None if length == "none" else r["length_mm"]
                found = answer(fitted, settings, [mine[v] for v in views], mm)
                guess, listed = found.species[0][0], truth in SPECIES
                row = dict(skull=r["key"], arm=arm, views=" + ".join(views), length=length)
                row |= dict(truth=truth, guess=guess, hit=int(guess == truth))
                row |= dict(accepted=int(found.listed), listed=int(listed))
                table.append(row | dict(family=int(listed and family(guess) == family(truth))))
    return table


def told(table):
    """Lines to read. Right names with and without the length, strangers refused and what was missed."""
    lines = []
    for arm, views in dict.fromkeys((r["arm"], r["views"]) for r in table):
        mine = [r for r in table if (r["arm"], r["views"]) == (arm, views)]
        plain, sized = ([r for r in mine if r["length"] == k] for k in ("none", "exact"))
        right = [
            f"{sum(r['hit'] for r in some)}/{sum(r['listed'] for r in some)}"
            for some in (plain, sized)
        ]
        away = [r for r in plain if not r["listed"]]
        missed = [(r["truth"], r["guess"]) for r in plain if r["listed"] and not r["hit"]]
        refused = f"refused {sum(not r['accepted'] for r in away)}/{len(away)}"
        lines.append(f"{arm:6} {views:22} {right[0]} with length {right[1]} {refused} {missed}")
    return lines
