"""Every picture that a person kept on the review sheets, as one table with its source, side and full-size address.

Reads notes-N.txt with the pages of sheets-N. Writes runs/E018/kept.csv.
"""

import csv
import re
from collections import Counter
from pathlib import Path

from shortlist18 import OUT, known, named

HERE = Path(__file__).parent
SIDE = dict(b="below", a="above", s="side")
KEYS = ("id", "label", "view", "hard", "source", "kind", "record", "who", "number", "date", "country", "url", "words", "list")


def noted():
    """File name, side and whether it is a hard one, from all notes. Later notes win."""
    out = {}
    for path in sorted(HERE.glob("notes-*.txt")):
        n = path.stem.split("-")[1]
        order = {(int(r["page"]), int(r["n"])): r["name"] for r in csv.DictReader((OUT / f"sheets-{n}/order.csv").open())}
        for line in path.read_text().splitlines():
            if line.startswith("#") or ":" not in line:
                continue
            page, some = line.split(":", 1)
            for word in some.split():
                number, side, hard = re.fullmatch(r"(\d+)([bas])(h?)", word).groups()
                out[order[int(page), int(number)]] = SIDE[side], bool(hard)
    return out


if __name__ == "__main__":
    have, rows = known(), []
    for file, (view, hard) in noted().items():
        r = have[file]
        rows.append(r | dict(label=named(r), view=view, hard=int(hard), kind=r.get("kind") or r["list"], record=r.get("record") or r.get("skull") or ""))
    with (OUT / "kept.csv").open("w") as f:
        w = csv.DictWriter(f, KEYS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), Counter(r["kind"] for r in rows))
    print(Counter(r["source"] for r in rows).most_common(30))
    for k, n in Counter(r["label"] for r in rows).most_common(60):
        print(f"{k:28}{n:4}", dict(Counter(r["kind"] for r in rows if r["label"] == k)), dict(Counter(r["view"] for r in rows if r["label"] == k)))
