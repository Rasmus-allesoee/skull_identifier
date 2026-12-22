"""Naturalis palatal photographs for the new labels it holds, ten per species.

naturalis14.py [--fetch]. Half from each sub-collection where possible, in hash order, one
photograph per animal. The archive is the pinned E001 copy.
"""

import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from leads14 import NEW

from skullaudit.naturalis import archive_rows
from skullbench.common import digest

OUT = Path("runs/E014")
CACHE = Path("data/previews")
PER = 10
SAME = {"Neovison vison": "Neogale vison", "Mustela vison": "Neogale vison"}


def animal(code):
    """Catalog number without a part letter, so cranium and jaw records stay together."""
    head, _, tail = code.rpartition(".")
    return head if tail.isalpha() and len(tail) == 1 else code


def candidates():
    pools = defaultdict(dict)
    for r in archive_rows(Path("data/raw/naturalis.zip"), Counter()):
        label = SAME.get(r["species"], r["species"])
        if label not in NEW or r.get("identificationQualifier"):
            continue
        photos = [m for m in r["media"] if m["description"].endswith("_pal")]
        if len(photos) != 1 or str(r["individualCount"]) != "1":
            continue
        code = r["catalogNumber"]
        pools[label].setdefault(
            animal(code),
            dict(
                label=label,
                kind="naturalis",
                source="Naturalis",
                collection=code.split(".")[0],
                catalog=code,
                record=r["occurrenceID"],
                country=r.get("country", ""),
                url=photos[0]["identifier"],
                rights="cc0",
            ),
        )
    return pools


def chosen():
    rows = []
    for _, pool in sorted(candidates().items()):
        order = sorted(pool.values(), key=lambda r: digest("E014:" + r["catalog"]))
        halves = [[r for r in order if r["collection"] == c] for c in ("RMNH", "ZMA")]
        small = min(len(halves[0]), len(halves[1]), PER // 2)
        first = halves[0][:small] + halves[1][:small]
        rest = [r for r in order if r not in first]
        rows += sorted(first + rest[: PER - len(first)], key=lambda r: r["catalog"])
    return [dict(r, key=f"14-n{i:02}") for i, r in enumerate(rows, 1)]


def source(r):
    return CACHE / digest(r["url"])


def fetch(rows):
    for r in rows:
        if source(r).exists():
            continue
        cmd = ["curl", "-fsSL", "--max-time", "60", "--max-filesize", "20000000", r["url"]]
        got = subprocess.run(cmd, capture_output=True)
        if got.returncode or got.stdout[:2] != b"\xff\xd8":
            print("failed", r["key"], got.returncode, flush=True)
        else:
            source(r).write_bytes(got.stdout)
        time.sleep(0.2)


if __name__ == "__main__":
    rows = chosen()
    print(len(rows), Counter((r["label"], r["collection"]) for r in rows))
    if "--fetch" in sys.argv:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch, (rows[i::4] for i in range(4))))
    held = [r for r in rows if source(r).exists()]
    print(len(held), "held", sum(source(r).stat().st_size for r in held), "bytes")
    (OUT / "naturalis.json").write_text(json.dumps(rows, indent=1))
