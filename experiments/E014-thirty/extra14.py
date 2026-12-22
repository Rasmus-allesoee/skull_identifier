"""Museum stoats and polecats: seven from Vancouver as references, twelve fresh from Naturalis.

extra14.py [--fetch]. Finders photographed one stoat and three polecats from below, so twelve
unseen Naturalis skulls join the confirmation, reported apart from the finds.
"""

import json
import sys

import museum14
from naturalis14 import OUT, PER, animal, candidates, fetch, source

from skullbench.common import digest

# Record and photograph showing the palate. The stoats are from Yukon and Nunavut, where the
# Eurasian species lives. Weasels further south now count as a separate species.
VANCOUVER = """1292012424:2 1292012045:2 1292006023:2 1292006095:2
1291998762:1 1291999322:1 1291999363:1"""
FRESH = 6


def chosen():
    want = dict(x.split(":") for x in VANCOUVER.split())
    mat = [r for r in museum14.leads() if want.get(r["record"]) == str(r["photo"])]
    if len(mat) != len(want):
        raise ValueError("A museum pick is missing")
    spare, pools = [], candidates()
    for label in ("Mustela erminea", "Mustela putorius"):
        order = sorted(pools[label].values(), key=lambda r: digest("E014:" + r["catalog"]))
        halves = [[r for r in order if r["collection"] == c] for c in ("RMNH", "ZMA")]
        small = min(len(halves[0]), len(halves[1]), PER // 2)
        first = halves[0][:small] + halves[1][:small]
        rest = [r for r in order if r not in first]
        used = {animal(r["catalog"]) for r in first + rest[: PER - len(first)]}
        spare += [r for r in rest if animal(r["catalog"]) not in used][:FRESH]
    mat = [dict(r, key=f"14-m{i}", half="reference") for i, r in enumerate(mat, 1)]
    spare = [dict(r, key=f"14-t{i:02}", half="confirmation") for i, r in enumerate(spare, 1)]
    return mat + spare


if __name__ == "__main__":
    rows = chosen()
    if "--fetch" in sys.argv:
        fetch(rows)
    print([(r["key"], r["label"], source(r).exists()) for r in rows])
    (OUT / "extra.json").write_text(json.dumps(rows, indent=1))
