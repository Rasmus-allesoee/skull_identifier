"""One table of pictures from the open web to download, from captions and from the previews of 3D scans.

Writes runs/E018/web.jsonl and runs/E018/upload/captioned/web.csv. Dogs, cats, cattle, horses and sheep have thousands of finds already, so only
captions that say skull and leave out the usual toys are kept for them, at most a few hundred each.
"""

import csv
import json
import re
from collections import Counter
from pathlib import Path

from captions18 import PATTERNS, leads

from skullbench.common import digest

OUT = Path("runs/E018")
PLENTY = ("Canis familiaris", "Bos taurus", "Felis catus", "Equus caballus", "Ovis aries", "mammal", "Phoca vitulina", "Rattus norvegicus", "Sus scrofa")
BAT = re.compile(r"bat (skull|crani)|skull of an? .{0,20}bat|myotis|plecotus|pipistrell|nyctalus|eptesicus|rhinolophus|fledermaus|chiroptera", re.I)
BONE = re.compile(r"skull|crani|sch[aä]e?del|cr[âa]ne|czaszk|calav|teschio|cr[áa]n", re.I)


def captions():
    count = Counter()
    for r in sorted(leads(), key=lambda r: digest(r["url"])):
        name = r["name"]
        if not name or (name == "Chiroptera" and not BAT.search(r["text"])):
            continue
        if name in PLENTY:
            if not r["spoken"] or count[name] >= 300:
                continue
            count[name] += 1
        yield dict(source="web caption", name=name, url=r["url"], text=r["text"][:300], seen=r["seen"][:160])


def scans():
    for m in json.loads((OUT / "sketchfab.json").read_text()):
        words = m["name"] + " " + (m.get("description") or "")[:300]
        name = next((k for k, p in PATTERNS.items() if p.search(m["name"])), "")
        if name and (BONE.search(words) or m["user"]["username"] == "MammalResearchInstitutePAS"):
            best = max(m["thumbnails"]["images"], key=lambda i: i["width"])
            yield dict(source="Sketchfab preview", name=name, url=best["url"], text=m["name"], seen=m["user"]["username"])


if __name__ == "__main__":
    found = {}
    for r in [*scans(), *captions()]:
        found.setdefault(r["url"], r | dict(id="web-" + digest(r["url"])[:16]))
    (OUT / "web.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found.values()))
    folder = OUT / "upload/captioned"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "web.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "url"])
        w.writerows((r["id"], r["url"]) for r in found.values())
    print(len(found), Counter(r["source"] for r in found.values()), Counter(r["name"] for r in found.values()).most_common())
