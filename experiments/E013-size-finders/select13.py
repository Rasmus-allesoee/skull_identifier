"""Palatal photographs picked from thumbnails, before any encoder saw a fresh skull.

select13.py [--fetch]. One photograph per record. The first number is the last six digits
of the iNaturalist observation or GBIF occurrence, the second the photo within it.
"""

import json
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import find13
import museum13

from skullbench.common import digest, lock

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E013")
CACHE = Path("data/previews")
FIELD = {
    "Martes foina": """902117:1 896911:1 886509:1 736977:2 502997:1 719518:3 091554:3 872539:1
        629094:2 563878:2 296268:2 184125:2 288336:3 890648:1 945845:1 338567:1 132332:2
        638519:4 739132:4 999223:2 620912:1 792708:3""",
    "Martes martes": """050252:2 270550:0 381380:2 539810:1 154109:1 564888:1 078591:1
        776219:1 686806:0 045409:0 247097:1 132432:0 382117:1""",
    "Mustela nivalis": "931325:3 475323:0",
    "Sciurus vulgaris": """084559:0 719275:1 916679:0 527585:2 176767:3 472274:2 047592:2
        985200:1 771187:2 802422:0 806937:4 181223:2 825986:2 328749:2 934684:2 363376:1
        162359:2 752884:1""",
    "Vulpes vulpes": """302402:2 360917:1 884728:0 806242:1 271935:0 158797:0 823725:0
        364345:1 993544:0 137742:2 689406:1 417868:4 887179:1 576904:3 535860:0 670039:1
        895929:0 064222:1 539983:1 367336:1 068212:2 318484:1 747038:2 079961:4 996979:2
        919088:1 198192:2 304218:0 510814:2 068744:1 825465:2 675374:1 295604:0 850806:1
        607961:1 749876:2 476703:3 137188:3 110986:0 408285:1""",
}
MUSEUM = {
    # Ten more ventral views in Chicago stay out. That server refuses automated requests.
    "Mustela nivalis": """997326:2 997598:2 999585:2 000088:2 000104:2 000440:2 000450:2
        006022:1 006034:1 006071:2 466400:2""",
    "Martes martes": "709253:3",
    "Sciurus vulgaris": "708262:0",
}


def chosen():
    rows = []
    for kind, picks, leads in (
        ("field", FIELD, find13.leads()),
        ("collection", MUSEUM, museum13.leads()),
    ):
        want = {
            (label, tail): int(photo)
            for label, text in picks.items()
            for tail, photo in (x.split(":") for x in text.split())
        }
        found = [r for r in leads if want.get((r["label"], r["record"][-6:])) == r["photo"]]
        if len(found) != len(want) or len({r["record"] for r in found}) != len(want):
            raise ValueError("A pick is missing or ambiguous")
        rows += [dict(r, kind=kind) for r in sorted(found, key=lambda r: (r["label"], r["record"]))]
    return [dict(r, key=f"13-{i:03}") for i, r in enumerate(rows, 1)]


def source(r):
    return CACHE / digest(r["url"])


def fetch(rows):
    for r in rows:
        if source(r).exists():
            continue
        cmd = ["curl", "-fsSL", "--max-time", "60", "--max-filesize", "20000000", r["url"]]
        got = subprocess.run(cmd, capture_output=True)
        if got.returncode or got.stdout[:1] == b"<":
            print("failed", r["key"], r["source"], got.returncode, flush=True)
        else:
            source(r).write_bytes(got.stdout)
        time.sleep(0.3)


if __name__ == "__main__":
    rows = chosen()
    print(len(rows), lock(rows))
    print(Counter((r["label"], r["kind"]) for r in rows))
    print("rights", Counter(r["rights"] for r in rows))
    people = Counter(r["catalog"] for r in rows if r["kind"] == "field")
    print("observers with several skulls", {k: n for k, n in people.items() if n > 1})
    if sys.argv[1:] == ["--fetch"]:
        (HERE / "selection.sha256").write_text(lock(rows) + "\n")
        (OUT / "selection.json").write_text(json.dumps(rows, indent=1))
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(fetch, (rows[i::5] for i in range(5))))
    held = [r for r in rows if source(r).exists()]
    print(len(held), "held", sum(source(r).stat().st_size for r in held), "bytes")
