"""Set whole finders aside for the unseen test of the January training, before anything of it is trained.

No finder is left whom nobody ever learned from, apart from the raccoons and deer of the last search. So people who posted few skulls stop teaching, with every photograph they have.
Encoders that start from their public weights have then never met them. The shipped pair has, so it cannot be compared on this set. It is compared on the development finds.

aside.py draw      picks at most one photograph per finder and writes the table for kaggle/looks.py
aside.py lock      leaves out what a person judged to be no cranium, writes the set world-finds-v2 and adds its finders to those who may never teach
Run with PYTHONPATH=src .venv/bin/python
"""

import csv
import io
import json
import sys
import tarfile
from collections import Counter
from pathlib import Path

from skullbench.common import digest
from skullid.species import SPECIES

NAME, OUT = "world-finds-v2", Path("runs/E019/upload/aside")
# Judged on 28 December 2026 before any was described. Lower jaws alone, teeth alone, a coin, a finger, leaves, bark, a seal without its head and things nobody can call a skull.
NOT = {14, 81, 101, 164, 210, 250, 357, 410, 422, 470, 511, 512, 547, 558, 567, 580, 600, 740}
FEW, NORTH, OTHERS, SPARE = 3, 11, 5, 1.1  # photographs of a finder, finds per species, and how many more are drawn than wanted
THIN = 50  # names with four to nine finds that give one of them
FRESH = ("Procyon lotor", "Odocoileus virginianus", "Didelphis virginiana", "Odocoileus hemionus")


def draw():
    leads = {}
    for r in map(json.loads, open("runs/E017/leads.jsonl")):
        leads[str(r["id"])] = r
    run = json.loads(Path("runs/E018/free-a/names.json").read_text())
    taught = [
        dict(r, name=n) for r, n in zip(run["rows"], run["names"], strict=True)
        if r["role"] == "teach" and r["world"] == "finds"
    ]  # fmt: skip
    more = list(csv.DictReader(open("runs/E019/upload/more/more.csv")))
    new = list(csv.DictReader(open("runs/E019/upload/new/new.csv")))
    away = json.loads(Path("runs/E019/upload/away/away.json").read_text())
    barred = set(away["check"]) | set(away["locked"])
    photos = Counter(r["who"] for r in (*taught, *more, *new))
    depth = Counter(r["label"] for r in (*taught, *more) if r["who"] not in away["locked"])
    world = {r["name"] for r in csv.DictReader(open("src/skullid/world.csv"))}
    known = {r["who"] for r in (*taught, *more)}

    thin = sorted((k for k, n in depth.items() if 4 <= n < 10 and k in world), key=digest)[:THIN]

    def wanted(k):
        most = NORTH if k in SPECIES else OTHERS
        return min(most, depth[k] // 10) if k in world and k not in thin else int(k in thin)

    pool = [r for r in taught if r["name"].startswith("crops/") and r["label"] not in FRESH]
    pool = [r for r in pool if leads[r["name"][6:-4]]["grade"] == "research"]
    pool += [r for r in new if r["label"] in FRESH and r["who"] not in known]
    pool = [r for r in pool if r["who"] not in barred and photos[r["who"]] <= FEW]
    europe = lambda r: leads.get(r["name"][6:-4], {}).get("europe", False)  # noqa: E731
    # Northern names come from Europe first, where the tool is used, for half of their places
    pool.sort(key=lambda r: digest("aside" + r["name"]))
    seen, count, out = set(), Counter(), []
    for first in (True, False):
        for r in pool:
            k = r["label"]
            most = round(wanted(k) * SPARE)
            if first and (k not in SPECIES or not europe(r) or count[k] >= most / 2):
                continue
            if r["who"] in seen or count[k] >= most:
                continue
            seen.add(r["who"])
            count[k] += 1
            out.append(
                dict(name=r["name"], label=k, view=r["view"], who=r["who"], look=1, europe=int(europe(r)))
            )  # fmt: skip
    out.sort(key=lambda r: (r["label"] not in SPECIES, r["label"], r["name"]))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "aside.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    gone = sum(photos[w] for w in seen)
    print(len(out), "drawn,", len(count), "species,", gone, "photographs stop teaching")
    print("northern", sum(count[k] for k in count if k in SPECIES), "of", len([k for k in count if k in SPECIES]), "species, from Europe", sum(r["europe"] for r in out))  # fmt: skip
    print({k: count[k] for k in SPECIES}, Counter(r["view"] for r in out))


def lock():
    from PIL import Image

    from skullbench import sets

    leads = {str(r["id"]): r for r in map(json.loads, open("runs/E017/leads.jsonl"))}
    # The raccoons and deer of the last search are not among the leads, GBIF knows where they lay
    number = {r["name"]: r["record"] for r in csv.DictReader(open("runs/E019/upload/new/new.csv"))}
    bones = {r["catalogNumber"]: r for r in map(json.loads, open("runs/E019/place/bones.jsonl"))}
    some, records, images = list(csv.DictReader(open(OUT / "aside.csv"))), [], {}
    with tarfile.open("runs/E019/looks-aside/looks-0.tar") as tar:
        for i, r in enumerate(some, 1):
            if i in NOT:
                continue
            photo = Path(r["name"]).stem
            key = f"20-w{len(records) + 1:04}{r['view'][0]}"
            images[key] = Image.open(io.BytesIO(tar.extractfile(r["name"]).read())).convert("RGB")
            lead = leads.get(photo)
            if not lead:
                b = bones[number[r["name"]]]
                at = [b["decimalLatitude"], b["decimalLongitude"]]
                lead = dict(record=b["catalogNumber"], created=(b["eventDate"] or "")[:10], where=at if at[0] is not None else None)
            records.append(
                dict(key=key, label=r["label"], view=r["view"], quality="", source="iNaturalist", kind="find", url=f"https://www.inaturalist.org/photos/{photo}", id=photo, name=r["name"],
                     record=lead["record"], finder=r["who"], date=lead["created"], place=lead["where"], pixels=digest(images[key].tobytes()))
            )  # fmt: skip
    path = Path("runs/E019/upload/away/away.json")
    away = json.loads(path.read_text())
    away["locked"] = sorted(set(away["locked"]) | {r["finder"] for r in records})
    path.write_text(json.dumps(away))
    print(len(some), "drawn,", len(records), "locked", sets.save_photos(NAME, records, images))
    print(len({r["label"] for r in records}), "species,", sum(r["label"] in SPECIES for r in records), "northern", Counter(r["view"] for r in records))  # fmt: skip


if __name__ == "__main__":
    dict(draw=draw, lock=lock)[sys.argv[1]]()
