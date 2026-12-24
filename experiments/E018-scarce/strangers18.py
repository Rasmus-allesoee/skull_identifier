"""Unseen mammals off the list for one more test of "another mammal", from iNaturalist finders that no set has used.

Writes runs/E018/strangers.json and runs/E018/upload/strangers/strangers.csv for the crops. Genera that never taught come first, then some of
the genera that only measured progress, all in hash order and at most one photograph per finder, record and side.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "E017-tuning"))
from leads17 import OUT as OLD  # noqa: E402
from leads17 import leads  # noqa: E402
from select17 import NEVER, chances  # noqa: E402
from teach17 import TABLE, withheld  # noqa: E402

from skullbench.common import digest, rows  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

OUT = Path("runs/E018")
SURE = 0.7
MOST = dict(never=9, withheld=5)  # photographs per genus and side

if __name__ == "__main__":
    teach = {Path(r["name"]).stem for r in rows(TABLE)}
    away = json.loads((OLD / "unseen.json").read_text())
    people = set(away["people"]) | set(away["earlier"])
    judged = set(away["photos"]) | set(away["reviewed"]) | teach
    sure, count, seen, out = chances(), Counter(), set(), []
    for r in sorted(leads(), key=lambda r: digest(f"E018:{r['record']}:{r['id']}")):
        view, chance, _ = sure.get(r["id"], ("", 0, 0))
        genus = r["label"].split()[0]
        if chance < SURE or r["id"] in judged or r["who"] in people or r["label"] in SPECIES or r["disagree"] or r["label"] == "Capra hircus":
            continue
        kind = "never" if genus in NEVER else "withheld" if withheld(r["label"]) else ""
        if not kind or (r["who"], r["record"], view) in seen or count[genus, view] >= MOST[kind]:
            continue
        seen.add((r["who"], r["record"], view))
        count[genus, view] += 1
        out.append(dict(r, view=view, chance=chance, kind=kind))
    (OUT / "strangers.json").write_text(json.dumps(out))
    folder = OUT / "upload/strangers"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "strangers.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "ext", "host"])
        w.writerows((r["id"], r["ext"], r["host"]) for r in out)
    print(len(out), Counter(r["kind"] for r in out), Counter(r["view"] for r in out), len({r["who"] for r in out}), "finders", len({r["label"].split()[0] for r in out}), "genera")
