"""Where does the gain from more finds per species stop?

depth15.py run DEPTH DRAW | table [--write]. Species with enough finds are cut down to DEPTH of them, drawn
by hash, while everything else stays as it is. The tested finder is always left out.
"""

import json
import sys
from collections import Counter, defaultdict

import numpy as np
from mix15 import CACHE, ENOUGH, LISTED, RESULTS, by_average, everything, rehearse

from skullbench.common import digest, write
from skullbench.north import FOLDS, macro, tally

DEPTHS = (1, 2, 4, 8, 15, 30, 60)
DRAWS = 3
LEVELS = (30, 60)  # species that can reach this depth form one curve


def cut(data, depth, draw):
    """Keep at most depth finds of every species in every training fold."""
    finds = data.worlds == "finds"
    order = sorted(np.flatnonzero(finds), key=lambda i: digest(f"E015:{draw}:{data.rows[i]['key']}"))
    keep = {f: ~finds for f in range(FOLDS)}
    for f in range(FOLDS):
        count = Counter()
        for i in order:
            if data.folds[i] != f and count[data.labels[i]] < depth:
                count[data.labels[i]] += 1
                keep[f][i] = True
    return keep


if __name__ == "__main__":
    data = everything()
    finds = np.flatnonzero(data.worlds == "finds")
    held = Counter(data.labels[finds])
    if sys.argv[1] == "run":
        depth, draw = map(int, sys.argv[2:4])
        keep, guess = cut(data, depth, draw), {}
        for f in range(FOLDS):
            part = rehearse(data, f, teach=False, use=keep[f])
            names = part["fitted"]["names"]
            at = np.searchsorted(names, LISTED)
            for i, k in zip(part["test"], by_average(part)[0][:, at].argmax(1), strict=True):
                guess[data.rows[i]["key"]] = str(LISTED[k])
        (CACHE / f"depth-{depth}-{draw}.json").write_text(json.dumps(guess))
        sys.exit()
    table = []
    for level in LEVELS:
        # One tenth of the finders is always left out, so a little more than level is needed.
        able = {k for k in held if held[k] >= level * 1.1}
        rows = [data.rows[i] for i in finds if data.labels[i] in able]
        for depth in (d for d in DEPTHS if d <= level):
            draws = defaultdict(list)
            for draw in range(DRAWS):
                path = CACHE / f"depth-{depth}-{draw}.json"
                if path.exists():
                    guess = json.loads(path.read_text())
                    hit, kin, _ = tally(rows, [guess[r["key"]] for r in rows])
                    draws["species"].append(macro(hit, ENOUGH))
                    draws["family"].append(macro(kin, ENOUGH))
            if draws:
                row = dict(reach=level, compared=len(able), skulls=len(rows), finds_per_species=depth)
                row |= {k: float(np.mean(v)) for k, v in draws.items()}
                table.append(row | dict(draws=len(draws["species"])))
                print(table[-1])
    if "--write" in sys.argv:
        write(RESULTS / "depth.csv", table)
