"""Finds that never taught and what becomes of them.

more.py list      writes the table of the 7,820 cropped finds that E017 and E018 left out, for kaggle/more.py
more.py extra     lists the photographs of bone records that nobody had listed yet, for the sorting model
more.py picked    lists the skulls that the sorting model found among them, for cropping and for kaggle/more.py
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


def finders():
    """The code of a finder from the name shown beside a record. GBIF gives no numbers, so they come from records that are in both lists.

    One name may stand for several people. Then all of them count, and one who may not teach is enough to keep the record out.
    """
    from skullbench.common import digest

    number = {}
    for r in map(json.loads, open("runs/E017/leads.jsonl")):
        number[str(r["record"])] = digest(r["who"])[:12]
    codes = {}
    for r in map(json.loads, open("runs/E019/place/bones.jsonl")):
        if r["catalogNumber"] in number:
            codes.setdefault(r["rightsHolder"], set()).add(number[r["catalogNumber"]])
    return codes


def picked(least=0.5, each=2):
    """At most so many photographs of a record from each side. GBIF only has names that iNaturalist calls settled. Those it lumps are left out."""
    from skullbench.common import digest

    lumped, codes = {"Cervus elaphus", "Canis lupus", "Taurotragus oryx"}, finders()
    barred = json.loads(Path("runs/E019/upload/away/away.json").read_text())
    about = {
        r["catalogNumber"]: r for r in map(json.loads, open("runs/E019/place/bones.jsonl"))
    }
    photos = {r["id"]: r for r in csv.DictReader(open(OUT / "extra" / "photos.csv"))}
    found = [
        r
        for p in sorted(Path("runs/E019").glob("sort-*/chances-*.csv"))
        for r in csv.DictReader(open(p))
    ]
    rows, picks, many, rng = [], [], Counter(), random.Random(19)
    kept_out = Counter()
    for r in sorted(found, key=lambda r: float(r["none"])):
        chance, photo = 1 - float(r["none"]), photos[r["id"]]
        b = about[photo["record"]]
        view = max(("below", "above", "side"), key=lambda v: float(r[v]))
        if chance < least or b["species"] in lumped or many[photo["record"], view] >= each:
            continue
        who = codes.get(b["rightsHolder"]) or {digest("name " + str(b["rightsHolder"]))[:12]}
        why = [k for k in ("locked", "check") if who & set(barred[k])]
        kept_out.update(why)
        if "locked" in why:
            continue
        many[photo["record"], view] += 1
        code = min(who & set(barred["check"])) if why else min(who)
        rows.append(
            dict(name=f"crops/{r['id']}.jpg", label=b["species"], view=view, world="finds", who=code, record=photo["record"],
                 trust=round(min(chance + 0.2, 1), 2), fresh=0, clue=0, look=0, sample=0)
        )  # fmt: skip
        picks.append(dict(id=r["id"], ext=photo["ext"], host=photo["host"]))
    for i in rng.sample(range(len(rows)), min(96, len(rows))):
        rows[i] |= dict(look=1, sample=1)
    write("new", "new.csv", rows)
    write("new", "new-picks.csv", picks)
    print(
        len(found),
        "sorted,",
        len(rows),
        "skulls of",
        len({r["record"] for r in rows}),
        "records",
    )
    print("finders who may not teach at all or not yet", dict(kept_out))
    print(Counter(r["label"] for r in rows).most_common(20), Counter(r["view"] for r in rows))


def write(name, file, rows):
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / file, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    dict(list=listed, extra=extra, picked=picked)[sys.argv[1]]()
