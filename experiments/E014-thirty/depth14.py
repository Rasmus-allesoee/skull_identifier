"""How much do more finder photographs per species help? After the confirmation was spent.

depth14.py [--write]. Reference and confirmation finds are pooled and tested with the frozen
setting, always without the tested observer, while the number of finds per species grows.
"""

import sys
from collections import Counter

import numpy as np
from mix14 import RESULTS, Data, chosen, macro, tally

from skullbench.common import write
from skullbench.features import NORTH, NORTH_TEST

DEPTHS = (1, 2, 4, 8, 14)

if __name__ == "__main__":
    setting, _ = chosen()
    data = Data(close=setting.pop("close"), spent=(NORTH_TEST,))
    finds = np.array([r["set"] in (NORTH, NORTH_TEST) and r["kind"] == "field" for r in data.rows])
    held = Counter(data.labels[finds])
    tested = finds & np.array([held[k] >= 14 for k in data.labels])
    rows, table = [r for r, t in zip(data.rows, tested, strict=True) if t], []
    for depth in DEPTHS:
        inside, _ = data.held_out(**setting | dict(limit=depth))
        guess = data.names[np.nan_to_num(inside, nan=-9).argmax(1)][tested]
        hit, kin, _ = tally(rows, guess)
        row = dict(finds_per_species=depth, skulls=len(rows), species=macro(hit), family=macro(kin))
        table.append(row | {k: sum(v) for k, v in sorted(hit.items())})
        print(*(f"{v:.3f}" if isinstance(v, float) else v for v in table[-1].values()), flush=True)
    print({k: len(v) for k, v in sorted(hit.items())})
    if "--write" in sys.argv:
        write(RESULTS / "depth.csv", table)
