"""Confirmation photographs picked from thumbnails, before any new encoder was scored."""

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from triage12 import HERE, leads

from skullbench.common import digest, lock

OUT = Path("runs/E012")
CACHE = Path("data/previews")
# Last six digits of the observation -> photo that shows the palate best. First one on ties.
FOXES = {
    "209326": 0,
    "248611": 2,
    "435687": 2,
    "753062": 1,
    "350065": 0,
    "069696": 0,
    "939438": 3,
    "791946": 3,
    "126018": 2,
    "438191": 2,
    "819784": 1,
    "547481": 2,
    "467361": 2,
    "017041": 2,
    "494039": 1,
    "337881": 0,
    "037772": 1,
    "536126": 1,
    "776086": 2,
    "131356": 1,
    "368085": 0,
    "252547": 2,
    "010703": 1,
    "069284": 1,
    "564541": 2,
    "592215": 1,
    "927325": 1,
    "356269": 1,
    "288804": 1,
    "765124": 2,
    "453470": 2,
    "740668": 2,
    "964865": 1,
    "962712": 2,
    "756641": 1,
    "031381": 0,
}


def chosen():
    squirrels = json.loads(Path("runs/E011/reserve.json").read_text())
    foxes = [r for r in leads() if FOXES.get(r["record"][-6:]) == r["photo"]]
    if len(foxes) != len(FOXES) or len({r["record"] for r in foxes}) != len(FOXES):
        raise ValueError("A pick is missing or ambiguous")
    rows = [dict(r, kind="collection") for r in squirrels] + [dict(r, kind="field") for r in foxes]
    return [dict(r, key=f"12-{i:02}") for i, r in enumerate(rows, 1)]


def source(r):
    return CACHE / digest(r["url"])


def fetch(rows):
    for r in rows:
        if source(r).exists():
            continue
        cmd = ["curl", "-fsSL", "--max-time", "60", "--max-filesize", "12000000", r["url"]]
        got = subprocess.run(cmd, capture_output=True)
        if got.returncode:
            print("failed", r["key"], r["source"], got.returncode, flush=True)
        else:
            source(r).write_bytes(got.stdout)
        time.sleep(1)


if __name__ == "__main__":
    rows = chosen()
    print(len(rows), lock(rows))
    if sys.argv[1:] == ["--fetch"]:
        (HERE / "selection.sha256").write_text(lock(rows) + "\n")
        (OUT / "selection.json").write_text(json.dumps(rows, indent=1))
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(fetch, (rows[:20], rows[20:])))
    held = [r for r in rows if source(r).exists()]
    print(len(held), "held", sum(source(r).stat().st_size for r in held), "bytes")
