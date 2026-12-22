"""Finder skull leads for every label from iNaturalist. Metadata first, thumbnails second.

find13.py [--fetch]. Cached pages and thumbnails stay local and are never refetched.
"""

import json
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

from skullbench import sets
from skullbench.common import digest

RAW = Path("data/raw/e013")
THUMBS = Path("data/previews/e013-thumbs")
API = "https://api.inaturalist.org/v1/observations"
TAXA = {
    "Callosciurus notatus": 45945,
    "Martes foina": 41800,
    "Martes martes": 41796,
    "Mustela nivalis": 569428,
    "Myotis mystacinus": 40314,
    "Pipistrellus pipistrellus": 40364,
    "Plecotus auritus": 40416,
    "Sciurus vulgaris": 46001,
    "Sundasciurus tenuis": 46150,
    "Vulpes vulpes": 42069,
}
FOX = "Vulpes vulpes"
# Evidence of presence is bone, the Skulls and Bones project, or the word in the text.
ROUTES = {
    "bone": dict(term_id=22, term_value_id=27),
    "project": dict(project_id=488),
    "text": dict(q="skull"),
}
FOX_LEADS = 150
PHOTOS = 6


def pages(label, route):
    page = 1
    while True:
        path = RAW / f"{label.replace(' ', '-').lower()}-{route}-{page}.json"
        if not path.exists():
            if "--fetch" not in sys.argv:
                raise FileNotFoundError(path)
            time.sleep(1.1)
            query = dict(ROUTES[route], taxon_id=TAXA[label], photos="true")
            query |= dict(per_page=200, page=page, order_by="id", order="asc")
            cmd = ["curl", "-fsS", "--compressed", "--max-time", "60", API + "?" + urlencode(query)]
            raw = subprocess.check_output(cmd)
            json.loads(raw)
            path.write_bytes(raw)
        found = json.loads(path.read_bytes())
        yield from found["results"]
        if page * 200 >= found["total_results"]:
            return
        page += 1


def used():
    """Observations and observers in any earlier scored set."""
    old = [
        r
        for name in ("independent-palatal-v1", "confirm-fox-squirrel-v1")
        for r in json.loads((sets.ROOT / name / "records.json").read_text())
        if r["source"] == "iNaturalist"
    ]
    return {r["record"] for r in old}


def observations(label):
    """Fresh observations, without anyone whose skull was scored before."""
    routes = ("bone",) if label == FOX else ROUTES
    seen = {str(r["id"]): r for route in routes for r in pages(label, route)}
    return seen


def leads():
    pools = {label: observations(label) for label in TAXA}
    old = used()
    people = {r["user"]["id"] for pool in pools.values() for k, r in pool.items() if k in old}
    people |= known_observers()
    for label, pool in pools.items():
        fresh = [k for k, r in pool.items() if k not in old and r["user"]["id"] not in people]
        fresh.sort(key=lambda k: digest("E013:" + k))
        if label == FOX:
            fresh = [k for k in fresh if any(p["license_code"] for p in pool[k]["photos"])]
            fresh = fresh[:FOX_LEADS]
        for k in fresh:
            r = pool[k]
            for i, p in enumerate(r["photos"][:PHOTOS]):
                yield dict(
                    label=label,
                    source="iNaturalist",
                    record=k,
                    photo=i,
                    catalog=f"observer {r['user']['id']}",
                    created=r["created_at"][:10],
                    grade=r["quality_grade"],
                    url=p["url"].replace("/square.", "/large."),
                    thumb=p["url"].replace("/square.", "/small."),
                    rights=(p["license_code"] or "all rights reserved").removeprefix("cc-"),
                    credit=p["attribution"],
                )


def known_observers():
    """Observer ids recorded with the earlier scored sets."""
    return {
        int(r["catalog"].split()[-1])
        for name in ("independent-palatal-v1", "confirm-fox-squirrel-v1")
        for r in json.loads((sets.ROOT / name / "records.json").read_text())
        if str(r.get("catalog", "")).startswith("observer ")
    }


def thumb(r):
    return THUMBS / digest(r["thumb"])


def fetch(rows):
    failed = 0
    for r in rows:
        if not thumb(r).exists():
            cmd = ["curl", "-fsSL", "--max-time", "25", "--max-filesize", "400000", r["thumb"]]
            got = subprocess.run(cmd, capture_output=True)
            failed += bool(got.returncode)
            if not got.returncode:
                thumb(r).write_bytes(got.stdout)
            time.sleep(0.1)
    return failed


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    THUMBS.mkdir(parents=True, exist_ok=True)
    rows = list(leads())
    per = {}
    for r in rows:
        per.setdefault((r["label"], r["record"]), r)
    print(len(rows), "photographs", len(per), "observations")
    for label in TAXA:
        mine = [r for r in per.values() if r["label"] == label]
        people = len({r["catalog"] for r in mine})
        print(f"{label:26}", len(mine), "observers", people, dict(Counter(r["rights"] for r in mine)))
    if "--thumbs" in sys.argv:
        with ThreadPoolExecutor(4) as pool:
            print("failed", sum(pool.map(fetch, (rows[i::4] for i in range(4)))))
