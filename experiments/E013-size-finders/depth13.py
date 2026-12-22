"""How many finds per species are needed, and does the small encoder do as well?"""

from statistics import mean

import numpy as np
from inputs13 import RESULTS
from mix13 import Data, scores, summary
from recipes13 import records
from stress13 import CHOICE

from skullbench.common import digest, write

DEPTHS = (0, 1, 2, 4, 8, 16)
REPEATS = 3

if __name__ == "__main__":
    bank, others = records()
    table = []
    for encoder in ("bioclip2", "dinov2-s"):
        data = Data(bank, others, encoder)
        finds, outside = data.worlds == "finds", data.folds >= 0
        for depth in (*DEPTHS, None):
            for repeat in range(REPEATS if depth else 1):
                allow = outside & ~finds
                for k in data.names:
                    mine = np.flatnonzero(finds & (data.labels == k))
                    mine = sorted(mine, key=lambda i: digest(f"{repeat}:{data.rows[i]['key']}"))
                    allow[mine if depth is None else mine[:depth]] = True
                if encoder != "bioclip2" and depth is not None:
                    continue
                guess = scores(data, **CHOICE, allow=allow).argmax(1)
                result, _ = summary(data, guess, outside)
                cells = {
                    k: (np.array(data.names)[guess[m]] == k).mean()
                    for k in data.names
                    if (m := np.flatnonzero(finds & (data.labels == k))).size >= 5
                }
                row = dict(encoder=encoder, finds="all" if depth is None else depth, repeat=repeat)
                table.append(row | result | dict(find_species=mean(cells.values())))
                print(*(f"{v:.3f}" if isinstance(v, float) else v for v in table[-1].values()), flush=True)
    write(RESULTS / "find-depth.csv", table)
