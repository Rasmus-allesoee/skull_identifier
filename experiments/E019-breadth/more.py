"""Finds that never taught and what becomes of them.

more.py list      writes the table of the 7,820 cropped finds that E017 and E018 left out, for kaggle/more.py
more.py extra     lists the photographs of bone records that nobody had listed yet, for the sorting model
Needs runs/E019/pool.json, which holds the finds with a clear view and an undisputed name.
"""

import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

OUT, POOL = Path("runs/E019/upload"), Path("runs/E019/pool.json")


def listed():
    from skullbench.common import digest

    world = {r["name"] for r in csv.DictReader(open("src/skullid/world.csv"))}
    pool = json.loads(POOL.read_text())
    count = Counter(r["label"] for r in pool)
    rows, rng = [], random.Random(19)
    sample = {r["id"] for r in rng.sample([r for r in pool if not r["fresh"]], 96)}
    for r in pool:
        if r["label"] not in world and count[r["label"]] < 2:
            continue
        trust = 1.0 if r["grade"] == "research" else 0.7 if r["agree"] else 0.4
        rows.append(
            dict(
                name=f"crops/{r['id']}.jpg", label=r["label"], view=r["view"], world="finds", who=digest(r["who"])[:12], record=r["record"],
                trust=round(trust * min(r["chance"] + 0.2, 1), 2), fresh=int(r["fresh"]), clue=int(r["clue"]), look=int(r["fresh"] or r["id"] in sample), sample=int(r["id"] in sample),
            )
        )  # fmt: skip
    write("more", "more.csv", rows)
    print(
        len(rows),
        "finds,",
        len({r["label"] for r in rows}),
        "species,",
        sum(r["fresh"] for r in rows),
        "of finders never seen",
    )


def extra():
    known = {str(json.loads(line)["record"]) for line in open("runs/E017/leads.jsonl")}
    rows = []
    for r in map(json.loads, open("runs/E019/place/bones.jsonl")):
        if r["catalogNumber"] in known or not r["species"]:
            continue
        for n, u in enumerate(r["photos"]):
            found = re.search(r"photos/(\d+)/\w+\.(\w+)", u)
            if found:
                rows.append(
                    dict(
                        id=found[1],
                        ext=found[2],
                        host="open",
                        record=r["catalogNumber"],
                        photo=n,
                    )
                )
    write("extra", "photos.csv", rows)
    print(len(rows), "photographs of", len({r["record"] for r in rows}), "records")


def write(name, file, rows):
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / file, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    dict(list=listed, extra=extra)[sys.argv[1]]()
