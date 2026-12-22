"""Lock the palatal photographs chosen from thumbnails, then fetch only those."""

import json
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

from triage import OUT, digest, leads

from skullbench.common import lock

HERE = Path(__file__).resolve().parent
CACHE = Path("data/previews")
# USNM names ventral views. This record's file shows a marked mandible instead.
NOT_CRANIUM = {"1319632074"}
SQUIRREL_CAP = 12
# Palatal views picked by eye from thumbnails: record -> zero-based photo within the record.
FIELD = {
    "Martes foina": {"35665": 2, "88131": 2},
    "Martes martes": {"22844": 1},
    "Mustela nivalis": {"30729": 3},
    "Sciurus vulgaris": {"09957": 2},
    "Vulpes vulpes": {
        "91892": 1,
        "21664": 3,
        "34166": 1,
        "52337": 2,
        "14540": 2,
        "91372": 2,
        "26114": 0,
        "86174": 1,
        "05529": 2,
        "54618": 2,
        "10143": 1,
        "18772": 2,
        "64764": 0,
        "72802": 0,
        "93623": 2,
        "37188": 2,
        "33177": 1,
        "40032": 1,
        "40835": 3,
    },
}
MUSEUM = {("MVZ", "63696"): 5, ("MVZ", "47252"): 0, ("NHMO", "45248"): 0}
MUSEUM |= {("NMV", "83467"): 2, ("YPM", "23623"): 0}
# Host answers automated requests with a challenge. Use only GBIF thumbnails already held.
THUMB_ONLY = {("MNHN", "82249"): 3, ("MNHN", "82331"): 1}


def chosen():
    groups = {}
    for r in leads():
        groups.setdefault((r["label"], r["source"], r["record"]), []).append(r)
    picks = []
    for (label, source, record), photos in groups.items():
        tail = record[-5:]
        if source == "USNM":
            named = [p for p in photos if p["ventral"]]
            if named and record not in NOT_CRANIUM:
                picks.append(dict(named[0], kind="collection"))
        elif source == "iNaturalist":
            if tail in FIELD.get(label, {}):
                picks.append(dict(photos[FIELD[label][tail]], kind="field"))
        elif (source, tail) in MUSEUM:
            picks.append(dict(photos[MUSEUM[source, tail]], kind="collection"))
        elif (source, tail) in THUMB_ONLY:
            pick = dict(photos[THUMB_ONLY[source, tail]], kind="collection")
            picks.append(dict(pick, url=pick["thumb"]))
    common = [r for r in picks if r["label"] == "Callosciurus notatus"]
    common.sort(key=lambda r: digest("E011:" + r["record"]))
    reserve = common[SQUIRREL_CAP:]
    held = {r["record"] for r in reserve}
    panel = [r for r in picks if r["record"] not in held]
    if len({r["record"] for r in panel}) != len(panel):
        raise ValueError("Repeated record")
    for i, r in enumerate(panel, 1):
        r["key"] = f"11-{i:02}"
    return panel, reserve


def source(r):
    return CACHE / digest(r["url"])


def fetch(rows):
    for r in rows:
        if source(r).exists():
            continue
        time.sleep(1)
        cmd = ["curl", "-fsSL", "--max-time", "60", "--max-filesize", "12000000", r["url"]]
        got = subprocess.run(cmd, capture_output=True)
        if got.returncode:
            print("failed", r["key"], r["source"], got.returncode, flush=True)
        else:
            source(r).write_bytes(got.stdout)


if __name__ == "__main__":
    panel, reserve = chosen()
    for r in panel:
        thumb = CACHE / "e011-thumbs" / digest(r["thumb"])
        if r["url"] == r["thumb"] and not source(r).exists():
            source(r).write_bytes(thumb.read_bytes())
    print(lock(panel), len(panel), "held back", len(reserve))
    print(Counter((r["label"], r["kind"]) for r in panel))
    (OUT / "panel.json").write_text(json.dumps(panel, indent=1))
    (OUT / "reserve.json").write_text(json.dumps(reserve, indent=1))
    if sys.argv[1:] == ["--fetch"]:
        if lock(panel) != (HERE / "selection.sha256").read_text().strip():
            raise ValueError("Selection changed")
        hosts = {}
        for r in panel:
            hosts.setdefault(urlsplit(r["url"]).netloc, []).append(r)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch, hosts.values()))
        print(sum(source(r).exists() for r in panel), "held")
        print(sum(source(r).stat().st_size for r in panel if source(r).exists()), "bytes")
