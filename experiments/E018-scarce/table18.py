"""The teaching table of E017 together with every spent test, for experiments that may look at all of it.

Writes runs/E018/upload/gap/gap.csv. Spent tests are development now, so they join the check rows. Skulls that other finders
posted too stay out.
"""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "E017-tuning"))
from places17 import shared  # noqa: E402
from teach17 import KEYS, SAME, TABLE, ranks  # noqa: E402

from skullbench import sets  # noqa: E402
from skullbench.common import digest, rows, write  # noqa: E402

SPENT = ("views-confirmation-v1", "tuning-confirmation-v1", "views-strangers-v1", "tuning-strangers-v1")
OUT = Path("runs/E018/upload/gap")

if __name__ == "__main__":
    twice, find = shared(), ranks()
    table = [r for r in rows(TABLE) if r["name"] not in twice]
    for s in SPENT:
        for r in sets.records_of(s):
            name = f"{s}/{r['key']}.jpg"
            if name in twice:
                continue
            label = SAME.get(r["label"], r["label"])
            genus, family = find(label)
            who = digest(r["catalog"].removeprefix("observer "))[:12]
            table.append(dict(name=name, label=label, genus=genus, family=family, view=r["view"], world="finds", who=who,
                              trust="1.0", role="check", reviewed="1"))  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "gap.csv", [{k: r[k] for k in KEYS} for r in table])
    print(len(table), Counter(r["role"] for r in table))
