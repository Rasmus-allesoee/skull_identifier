"""Finder photographs picked by eye for their view, before any encoder named one.

finds14.py [--fetch A/B]. picks.csv holds the species, the last six digits of the observation
and the photo within it.
"""

import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from naturalis14 import source
from views14 import LATE, OUT, leads

from skullbench.common import rows

HERE = Path(__file__).resolve().parent


def chosen():
    want = {(r["label"], r["record"]): int(r["photo"]) for r in rows(HERE / "picks.csv")}
    found = [r for r in leads() if want.get((r["label"], r["record"][-6:])) == r["photo"]]
    if len(found) != len(want) or len({(r["label"], r["record"]) for r in found}) != len(want):
        raise ValueError("A pick is missing or ambiguous")
    found.sort(key=lambda r: (r["label"], r["record"]))
    return [dict(r, key=f"14-f{i:03}") for i, r in enumerate(found, 1)]


def fetch(todo):
    for n in range(0, len(todo), 20):
        cmd = ["curl", "-sSL", "--fail", "--max-time", "150"]
        for r in todo[n : n + 20]:
            cmd += [r["url"], "-o", str(source(r))]
        subprocess.run(cmd, capture_output=True)
        time.sleep(0.3)


if __name__ == "__main__":
    picks = chosen()
    if "--fetch" in sys.argv:
        part, parts = map(int, sys.argv[2].split("/"))
        fetch([r for r in picks[part::parts] if not source(r).exists()])
        sys.exit()
    held = [r for r in picks if source(r).exists()]
    print(len(picks), "picks", len(held), "held", sum(source(r).stat().st_size for r in held))
    print("late", sum(r["created"] >= LATE for r in picks), Counter(r["rights"] for r in picks))
    print("observers", len({r["catalog"] for r in picks}))
    (OUT / "finds.json").write_text(json.dumps(picks, indent=1))
