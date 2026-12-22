"""Rank thumbnails by how likely they show a palate, so review can start with those.

views14.py train | views14.py fetch A/B | views14.py rank A/B. DINOv2-S on thumbnails, trained on the views picked
by hand in E013. It never sees a species name and it only orders photographs for review.
"""

import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from leads14 import EUROPE, NEW, OLD, OUTSIDE, TAXA, observations
from PIL import Image

from skullbench import sets
from skullbench.common import digest
from skullbench.features import WEIGHTS
from skullid.encoders import Encoder
from skullid.whiten import unit

OUT = Path("runs/E014")
THUMBS = Path("data/previews/e014-thumbs")
E013 = Path("data/previews/e013-thumbs")
LATE = "2024-05-01"  # BioCLIP 2 cannot have trained on uploads after April 2024
PHOTOS = 5
CAP = {label: 130 for label in NEW} | {label: 40 for label in OUTSIDE}
# Species whose palates turned out scarce get more leads, in the same order.
CAP |= {"Vulpes vulpes": 200, "Ovis aries": 330, "Capreolus capreolus": 300}
CAP |= {"Cervus elaphus": 300, "Phoca vitulina": 330, "Halichoerus grypus": 200}


def seen_people():
    """Observers and observations already in an earlier scored set."""
    people, records = set(), set()
    for name in ("independent-palatal-v1", "confirm-fox-squirrel-v1", "fresh-palatal-v1"):
        for r in json.loads((sets.ROOT / name / "records.json").read_text()):
            if str(r.get("catalog", "")).startswith("observer "):
                people.add(int(r["catalog"].split()[-1]))
                records.add(str(r["record"]))
    return people, records


def leads():
    """Late uploads first, then European ones, then hash order. Old labels need no more
    finds as references, so only foxes get new leads and only late ones."""
    people, used = seen_people()
    for label in TAXA:
        if label in OLD and label != "Vulpes vulpes":
            continue
        pool = [r for k, r in observations(label).items() if k not in used]
        if label == "Vulpes vulpes":
            pool = [
                r for r in pool if r["user"]["id"] not in people and r["created_at"] >= LATE
            ]
        pool.sort(
            key=lambda r: (
                r["created_at"] < LATE,
                EUROPE not in (r.get("place_ids") or []),
                digest(f"E014:{r['id']}"),
            )
        )
        for r in pool[: CAP[label]]:
            for i, p in enumerate(r["photos"][:PHOTOS]):
                yield dict(
                    label=label,
                    kind="field",
                    source="iNaturalist",
                    record=str(r["id"]),
                    photo=i,
                    catalog=f"observer {r['user']['id']}",
                    created=r["created_at"][:10],
                    grade=r["quality_grade"],
                    europe=EUROPE in (r.get("place_ids") or []),
                    url=p["url"].replace("/square.", "/large."),
                    thumb=p["url"].replace("/square.", "/small."),
                    rights=(p["license_code"] or "all rights reserved").removeprefix("cc-"),
                    credit=p["attribution"],
                )


def thumb(r):
    return THUMBS / digest(r["thumb"])


def fetch(rows):
    """Several files per connection, which is quicker and lighter on the server."""
    todo = [r for r in rows if not thumb(r).exists()]
    for n in range(0, len(todo), 40):
        cmd = ["curl", "-sSL", "--max-time", "120", "--fail"]
        for r in todo[n : n + 40]:
            cmd += [r["thumb"], "-o", str(thumb(r))]
        subprocess.run(cmd, capture_output=True)
        time.sleep(0.3)
    print("missing", sum(not thumb(r).exists() for r in rows), "of", len(rows))


def embed(paths, store):
    """Append one unit vector per readable thumbnail, resuming from what is there."""
    done = set(stored(store.name.split("-")[0] + "-*.jsonl"))
    model = Encoder("dinov2-s", WEIGHTS["dinov2-s"], 1)
    with store.open("a") as f:
        for p in paths:
            if p.name in done or not p.exists():
                continue
            try:
                with Image.open(p) as im:
                    x = model(im.convert("RGB"))
            except OSError:
                continue
            f.write(json.dumps(dict(name=p.name, x=[round(v, 5) for v in x])) + "\n")


def stored(pattern):
    found = {}
    for path in OUT.glob(pattern):
        for line in path.open():
            r = json.loads(line)
            found[r["name"]] = r["x"]
    return found


def ridge(x, y, weight, amount=30.0):
    x = np.c_[x, np.ones(len(x))]
    return np.linalg.solve((x.T * weight) @ x + amount * np.eye(x.shape[1]), (x.T * weight) @ y)


if __name__ == "__main__":
    mode = sys.argv[1]
    part, parts = map(int, sys.argv[2].split("/")) if sys.argv[2:] else (0, 1)
    if mode in ("fetch", "rank", "count"):
        rows = list(leads())
        if mode == "count":
            for label in dict.fromkeys(r["label"] for r in rows):
                mine = {r["record"]: r for r in rows if r["label"] == label}.values()
                print(f"{label:26}", len(mine), "late", sum(r["created"] >= LATE for r in mine),
                      "europe", sum(r["europe"] for r in mine),
                      "photos", sum(r["label"] == label for r in rows))
            print(len(rows), Counter(r["rights"] for r in rows).most_common(4))
        elif mode == "fetch":
            fetch(rows[part::parts])
        else:
            embed([thumb(r) for r in rows[part::parts]], OUT / f"views-{part}.jsonl")
    elif mode == "train":
        old = Path(__file__).resolve().parent.parent / "E013-size-finders"
        sys.path.insert(0, str(old))
        import find13  # noqa: E402
        from select13 import FIELD  # noqa: E402

        rows = [r for r in find13.leads() if find13.thumb(r).exists()][part::parts]
        embed([find13.thumb(r) for r in rows], OUT / f"train-{part}.jsonl")
        if parts > 1:
            sys.exit()
        got = stored("train-*.jsonl")
        rows = [r for r in rows if find13.thumb(r).name in got]
        want = {
            (k, *(x.split(":"))) for k, text in FIELD.items() for x in text.split()
        }
        picked = {(k, rec) for k, rec, _ in want}
        y = np.array([(r["label"], r["record"][-6:], str(r["photo"])) in want for r in rows], float)
        # Other photographs of a picked skull may be palates too, so they do not count.
        use = np.array([bool(v) or (r["label"], r["record"][-6:]) not in picked for r, v in zip(rows, y, strict=True)])
        x = unit(np.array([got[find13.thumb(r).name] for r in rows]))
        weight = np.where(y > 0, use.sum() / max(y.sum(), 1), 1.0) * use
        names = np.array([r["label"] for r in rows])
        score = np.zeros(len(rows))
        for k in set(names):
            test = names == k
            w = ridge(x[~test], y[~test], weight[~test])
            score[test] = np.c_[x[test], np.ones(test.sum())] @ w
        for share in (0.1, 0.15, 0.2, 0.25, 0.3, 0.4):
            cut = np.quantile(score[use], 1 - share)
            print(f"top {share:.0%}: finds {(score[y > 0] >= cut).mean():.0%} of {int(y.sum())} palates")
        np.save(OUT / "view-model.npy", ridge(x, y, weight))
