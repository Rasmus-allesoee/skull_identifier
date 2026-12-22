"""Look for skulls of scarce species among records that nobody marked as bone.

scan15.py list | fetch A/B | embed A/B | rank | photos. Only the first photograph of each record is
glanced at. Bones learn from marked records, living animals from the unmarked ones. scan-picks.csv holds the records in which a
person then saw a skull, and photos lists every photograph of those.
"""

import glob
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from leads15 import SCARCE, leads
from views15 import LEADS as BONES
from views15 import OUT, THUMBS, picked

from skullaudit import views
from skullaudit.finds import photos
from skullbench.common import digest
from skullbench.common import rows as rows_of
from skullbench.features import WEIGHTS

HERE = Path(__file__).resolve().parent
LEADS = OUT / "scan-leads.json"
KEEP = 0.5  # chance of bone above which all photographs of a record are looked at


def unmarked():
    """First photographs of records that no other route found."""
    marked, known = leads(), picked()
    for label, mine in leads(("scan",)).items():
        for k, r in mine.items():
            if label in SCARCE and k not in marked[label] and (label, k[-6:]) not in known:
                yield next(photos(r, label, 1))


def marked(most=250):
    """First photographs of marked bones, for training."""
    count = Counter()
    for r in sorted(json.loads(BONES.read_text()), key=lambda r: digest("E015:" + r["record"])):
        if r["photo"] == 0 and count[r["label"]] < most:
            count[r["label"]] += 1
            yield r


def quick():
    return views.stored(glob.glob(str(OUT / "glance-*.jsonl")))


def listed():
    return json.loads(LEADS.read_text())


def rank():
    """Records likely to show bone, best first within each species."""
    found = quick()
    bone = [r for r in marked() if views.name(r["thumb"]) in found]
    pool = [r for r in listed() if views.name(r["thumb"]) in found]
    get = lambda rows: np.array([found[views.name(r["thumb"])] for r in rows])  # noqa: E731
    a, b = get(bone), get(pool)
    half = np.array([int(digest("glance:" + r["record"]), 16) % 2 for r in pool])
    score = np.zeros(len(pool))
    for side in (0, 1):
        rest = b[half != side]
        x, y = np.concatenate([a, rest]), np.r_[np.ones(len(a)), np.zeros(len(rest))]
        # Some unmarked records are bones, so living animals are learned with little weight.
        model = views.train(x, y, np.where(y > 0, len(rest) / len(a) / 3, 1.0))
        score[half == side] = views.score(model, b[half == side])
    order = np.argsort(-score)
    return [dict(pool[i], bone=round(float(score[i]), 4)) for i in order]


if __name__ == "__main__":
    mode = sys.argv[1]
    part, parts = map(int, sys.argv[2].split("/")) if sys.argv[2:] else (0, 1)
    if mode == "list":
        found = sorted(unmarked(), key=lambda r: SCARCE.index(r["label"]))
        LEADS.write_text(json.dumps(found))
        print(len(found), Counter(r["label"] for r in found))
    elif mode == "fetch":
        print("missing", views.fetch([r["thumb"] for r in listed()][part::parts], THUMBS))
    elif mode == "embed":
        paths = [THUMBS / views.name(r["thumb"]) for r in listed()][part::parts]
        encode = views.Glance(WEIGHTS["dinov2-s"])
        views.glance(paths, OUT / f"glance-scan-{part}.jsonl", set(quick()), encode)
    elif mode == "photos":
        picks = {(d["label"], d["record"]) for d in rows_of(HERE / "scan-picks.csv")}
        found = []
        for label, mine in leads(("scan",)).items():
            for k, r in mine.items():
                if (label, k) in picks:
                    found += photos(r, label, 6)
        (OUT / "scan-photos.json").write_text(json.dumps(found))
        print(len(picks), "records", len(found), "photographs")
    else:
        rows = rank()
        print(len(rows), Counter(r["label"] for r in rows if r["bone"] >= KEEP))
        (OUT / "scan.json").write_text(json.dumps([r for r in rows if r["bone"] >= 0.1]))
