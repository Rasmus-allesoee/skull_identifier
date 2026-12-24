"""The table that teaches after E018: everything of E017, new skulls from museums that taught before, and the spent tests as check rows.

Writes runs/E018/upload/full/full.csv. A run with the setting everyone lets the check rows teach as well.
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "E017-tuning"))
from lock18 import TEACHERS  # noqa: E402
from teach17 import KEYS, SAME, ranks  # noqa: E402

from skullbench import sets  # noqa: E402
from skullbench.common import digest, rows, write  # noqa: E402

OUT = Path("runs/E018/upload/full")
OWN = {"Mustela frenata": "Neogale frenata", "Mustela vison": "Neogale vison"}

if __name__ == "__main__":
    table, find = rows("runs/E018/upload/gap/gap.csv"), ranks()
    known = {r["label"]: (r["genus"], r["family"]) for r in table}
    for r in sets.records_of(TEACHERS):
        label = OWN.get(r["label"], SAME.get(r["label"], r["label"]))
        genus, family = known.get(label) or find(label)
        table.append(dict(name=f"fresh/{digest(r['id'])[:16]}.jpg", label=label, genus=genus, family=family, view=r["view"], world="museums",
                          who=r["finder"], trust="1.0", role="teach", reviewed="1"))  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "full.csv", [{k: r[k] for k in KEYS} for r in table])
    new = [r for r in table if r["name"].startswith("fresh/")]
    print(len(table), Counter(r["role"] for r in table), len(new), "new teachers", Counter(r["label"] for r in new).most_common(8), json.dumps(sorted({r["label"] for r in new} - set(known))))
