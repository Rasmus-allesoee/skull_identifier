"""Everything a person ever said about the view of a photograph, as examples for the sorting model.

views17.py writes runs/E017/upload/leads/labels.csv with the photograph, the view or none, and the finder.
"""

import json
from collections import Counter
from pathlib import Path

from skullbench import sets
from skullbench.common import digest, rows, write
from skullbench.photos import split

HERE = Path(__file__).resolve().parent.parent
OUT = Path("runs/E017/upload/leads")
VIEWS = ("below", "above", "side")


def said():
    """{photo number: (view, finder)}. Later and more direct judgements win."""
    pool = json.loads(Path("runs/E016/pool.json").read_text())
    place = {(r["label"], r["record"], str(r["photo"])): r for r in pool}
    by_thumb = {digest(r["thumb"]): r for r in pool}
    found = {}

    def add(r, view):
        found[split(r["url"])[0]] = view, r["catalog"].removeprefix("observer ")

    for d in rows(HERE / "E016-views/views.csv"):
        if d["name"] in by_thumb and d["view"] in (*VIEWS, "none", "front"):
            add(by_thumb[d["name"]], d["view"] if d["view"] in VIEWS else "none")
    for d in rows(HERE / "E015-depth/review.csv"):
        r = place.get((d["label"], d["record"], d["photo"]))
        if r and d["status"] != "wrong":
            add(r, "below" if d["status"] == "keep" else "none")
    for d in rows(HERE / "E016-views/review.csv"):
        r = place.get((d["label"], d["record"], d["photo"]))
        if r and d["status"] != "wrong":
            add(r, d["view"] if d["status"] == "keep" else "none")
    for lock in sorted(sets.LOCKS.glob("*.sha256")):
        if (sets.ROOT / lock.stem / "records.json").exists():
            for r in sets.records_of(lock.stem):
                if r.get("kind") == "field" and "inaturalist" in r["url"]:
                    add(r, r.get("view", "below"))
    return found, pool


if __name__ == "__main__":
    found, pool = said()
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "labels.csv", [dict(id=k, view=v, who=digest(w)[:12]) for k, (v, w) in sorted(found.items())])
    print(len(found), Counter(v for v, _ in found.values()))
    links = {split(r["url"])[0]: split(r["url"]) for r in pool}
    print(len(set(found) - set(links)), "labelled photographs outside the pool")
