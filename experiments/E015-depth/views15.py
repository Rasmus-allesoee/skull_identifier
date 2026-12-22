"""Fetch and describe the thumbnails of all leads, then score their view.

views15.py train | list | fetch A/B | glance A/B | embed A/B. Leads come newest first, then
European, then in hash order, and common species stop at CAP observations. A quick look at 112
pixels drops the least likely photographs of the common species before the full look at 224. Workers
read one short list, since the raw metadata is large.
"""

import glob
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from leads15 import LATE, TAXA, leads

from skullaudit import views
from skullaudit.finds import in_europe, photos
from skullbench import sets
from skullbench.common import digest, rows
from skullbench.features import WEIGHTS
from skullid.encoders import Encoder

OUT = Path("runs/E015")
THUMBS = Path("data/previews/e015-thumbs")
MODEL = OUT / "view-model.npy"
QUICK = OUT / "quick-model.npy"
LEADS = OUT / "leads.json"
CAP = 600
OTHERS = 50  # observations per species off the list
PHOTOS = 4
# Share of photographs that get the full look, by how many observations a species has.
WORTH = ((400, 0.25), (130, 0.5), (0, 1.0))
WORTH_OTHERS = 0.7  # for species off the list, whose skulls are less like the examples
WORTH_DEEPER = 0.6  # for listed species whose palates turned out scarcer
DEEPER = ("Capreolus capreolus", "Cervus elaphus", "Sus scrofa", "Ovis aries", "Meles meles")
DEEPER += ("Phoca vitulina", "Halichoerus grypus", "Lepus europaeus")
E014 = Path("experiments/E014-thirty")


EARLIER = ("independent-palatal-v1", "confirm-fox-squirrel-v1", "fresh-palatal-v1")


def picked():
    """Observations reviewed as skulls seen from below in any earlier experiment."""
    old = [r for name in EARLIER for r in json.loads((sets.ROOT / name / "records.json").read_text())]
    known = {(r["label"], str(r["record"])[-6:]) for r in old if r["kind"] == "field"}
    return known | {(r["label"], r["record"]) for r in rows(E014 / "picks.csv")}


def ordered(pool):
    return sorted(
        pool, key=lambda r: (r["created_at"] < LATE, not in_europe(r), digest(f"E015:{r['id']}"))
    )


def candidates():
    """Photographs of every new lead, listed species first."""
    known = picked()
    for modes, cap in ((("bones", "words"), CAP), (("outside",), OTHERS)):
        for label, mine in leads(modes).items():
            new = [r for r in mine.values() if (label, str(r["id"])[-6:]) not in known]
            for r in ordered(new)[:cap]:
                yield from photos(r, label, PHOTOS)


def extra():
    """All photographs of the records that the scan of unmarked ones turned up."""
    path = OUT / "scan-photos.json"
    return json.loads(path.read_text()) if path.exists() else []


def vectors(kind="views"):
    return views.stored(glob.glob(str(OUT / f"{kind}-*.jsonl")))


def train():
    """Learn the view from E014, where every palate was picked by eye."""
    sys.path.insert(0, str(E014))
    import views14

    found = views.stored(glob.glob("runs/E014/views-*.jsonl"))
    pool = [r for r in views14.leads() if views14.thumb(r).name in found]
    want = {(r["label"], r["record"], int(r["photo"])) for r in rows(E014 / "picks.csv")}
    key = [(r["label"], r["record"][-6:], r["photo"]) for r in pool]
    y = np.array([k in want for k in key], float)
    # Another photograph of a picked skull may be a palate too, so it teaches nothing.
    use = np.array([k in want or k[:2] not in picked() for k in key])
    x = np.array([found[views14.thumb(r).name] for r in pool])
    weight = np.where(y > 0, 5.0, 1.0)
    np.save(MODEL, views.train(x[use], y[use], weight[use]))
    paths = [views14.thumb(r) for r, u in zip(pool, use, strict=True) if u]
    views.glance(paths, OUT / "past-0.jsonl", vectors("past"), views.Glance(WEIGHTS["dinov2-s"], 3))
    quick = vectors("past")
    x = np.array([quick[p.name] for p in paths])
    np.save(QUICK, views.train(x, y[use], weight[use]))
    print(int(y.sum()), "palates among", int(use.sum()), "photographs")


def worthwhile(rows):
    """Everything from scarce species, and the likelier part of the common ones."""
    found, model = vectors("glance-leads"), np.load(QUICK)
    rows = [r for r in rows if views.name(r["thumb"]) in found]
    score = views.score(model, np.array([found[views.name(r["thumb"])] for r in rows]))
    labels, chosen = np.array([r["label"] for r in rows]), []
    for label in sorted(set(labels)):
        mine = np.flatnonzero(labels == label)
        size = len({rows[i]["record"] for i in mine})
        share = next(s for least, s in WORTH if size > least) if label in TAXA else WORTH_OTHERS
        share = WORTH_DEEPER if label in DEEPER else share
        best = mine[np.argsort(-score[mine])][: int(np.ceil(share * len(mine)))]
        chosen += [rows[i] for i in best]
    return chosen


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    mode = sys.argv[1]
    part, parts = map(int, sys.argv[2].split("/")) if sys.argv[2:] else (0, 1)
    if mode == "train":
        train()
        sys.exit()
    if mode == "list":
        found = list(candidates())
        LEADS.write_text(json.dumps(found))
        seen = Counter(r["label"] for r in found)
        records = {k: len({r["record"] for r in found if r["label"] == k}) for k in seen}
        print(len(found), "photographs", {k: (records[k], seen[k]) for k in seen})
        sys.exit()
    todo = json.loads(LEADS.read_text())
    if mode == "embed":
        todo = worthwhile(todo)
    todo += extra()
    paths = [THUMBS / views.name(r["thumb"]) for r in todo][part::parts]
    if mode == "fetch":
        print("missing", views.fetch([r["thumb"] for r in todo][part::parts], THUMBS))
    elif mode == "glance":
        encode = views.Glance(WEIGHTS["dinov2-s"])
        views.glance(paths, OUT / f"glance-leads-{part}.jsonl", set(vectors("glance-leads")), encode)
    elif mode == "embed":
        encode = Encoder("dinov2-s", WEIGHTS["dinov2-s"], 1)
        views.embed(paths, OUT / f"views-{part}.jsonl", set(vectors()), encode)
