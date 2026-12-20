"""Count specimen anchors in MCPA2's public code indexes. No photo downloads."""

import json
import re
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path

BASE = "https://dept.dokkyomed.ac.jp/dep-m/macro/mammal/en/"


def read(path):
    dest = Path("data/raw/mcpa") / path
    if not dest.exists():
        dest.parent.mkdir(exist_ok=True, parents=True)
        time.sleep(1)
        dest.write_bytes(
            subprocess.check_output(["curl", "-fsSL", "--retry", "2", BASE + path])
        )
    return dest.read_text(errors="replace")


def main():
    Path("runs").mkdir(exist_ok=True)
    indexes = re.findall(r'href="(specimen_no/index_\w+.html)"', read("index_spec.html"))
    pages = [read(i) for i in indexes]
    pages.extend(
        read("specimen_no/" + x) for x in re.findall(r'href="(\d{4}.html)"', "".join(pages))
    )
    d = defaultdict(set)
    for code, label in re.findall(
        r'#(\w+_\d+)"[^\n]*?<span class="italic">([^<]+)</span>', "".join(pages)
    ):
        d[label].add(code)
    counts = Counter({k: len(v) for k, v in d.items()})
    report = dict(
        pages=len(pages),
        specimens=sum(counts.values()),
        labels=len(counts),
        depth={n: sum(x >= n for x in counts.values()) for n in (5, 10, 20)},
        top=counts.most_common(15),
    )
    Path("runs/mcpa.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    main()
