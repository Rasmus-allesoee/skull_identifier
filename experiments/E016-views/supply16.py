"""How many skulls the cached photographs hold per species and view, and where they went.

supply16.py [--write]. likely counts finders with a photograph that probably shows the view, one skull
each. kept is the share a person kept of those that were looked at.
"""

import sys
from collections import Counter

from leads16 import NAMES, TAXA, known
from select16 import one_each, skulls
from views16 import VIEWS

from skullbench import features as f
from skullbench import sets
from skullbench.common import rows, write

OLD = (f.PANEL, f.CONFIRM, f.FRESH, f.NORTH, f.NORTH_TEST, f.DEEP, f.DEEP_TEST, f.STRANGERS)
OLD += (f.STRANGERS_TEST, f.OUTSIDE, f.OUTSIDE_TEST)


def table():
    likely, judged, kept = Counter(), Counter(), Counter()
    for label, mine in one_each(skulls(), known()[1]).items():
        for *_, m in mine:
            likely.update((label, v) for v in m)
    for d in rows("experiments/E016-views/review.csv"):
        judged[d["label"], d["view"]] += 1
        kept[d["label"], d["view"]] += d["status"] == "keep"
    lent, unseen = Counter(), Counter()
    for s in (*OLD, f.VIEWS, f.VIEWS_OUTSIDE, f.VIEWS_TEST):
        for r in sets.records_of(s):
            if r.get("kind") == "field":
                (unseen if s == f.VIEWS_TEST else lent)[r["label"], r.get("view", "below")] += 1
    museum = Counter()
    for s in ("naturalis-palatal-images-v1", *OLD, f.VIEWS_MUSEUM):
        for r in sets.records_of(s):
            if r.get("kind", "naturalis") != "field":
                museum[r["label"], r.get("view", "below")] += 1
    for label in (*TAXA, *NAMES):
        row = dict(species=label)
        for v in VIEWS:
            k = label, v
            row |= {
                f"{v}_likely": likely[k],
                f"{v}_kept_share": round(kept[k] / judged[k], 2) if judged[k] else "",
                f"{v}_reference_finds": lent[k],
                f"{v}_museum": museum[k],
                f"{v}_unseen": unseen[k],
            }
        yield row


if __name__ == "__main__":
    found = list(table())
    for r in found:
        print(f"{r['species']:26}", *("/".join(str(r[f"{v}_{c}"]) for c in ("likely", "reference_finds", "museum", "unseen")).rjust(16) for v in VIEWS))
    for v in VIEWS:
        print(v, {c: sum(r[f"{v}_{c}"] for r in found) for c in ("likely", "reference_finds", "museum", "unseen")})
    if "--write" in sys.argv:
        from pathlib import Path

        Path("results/E016").mkdir(parents=True, exist_ok=True)
        write("results/E016/supply.csv", found)
