"""Name the pictures of the second ground test with a frozen pair of runs, from stored vectors.

judge18.py WAYS COLOUR GREY. WAYS is what worth.py stored for the colour run. The grey run described the same pictures itself. Prints how many finds
are named on each ground, for each run and for both together.
"""

import json
import sys
from pathlib import Path

import numpy as np
from freeze18 import WAY, arm, best, few_of, held_by, vectors

from skullbench.common import write
from skullid.identify import seen

ways, colour, grey = sys.argv[1:]
truth = json.loads(Path("runs/E018/upload/ways2/truth.json").read_text())
unit = lambda x: x / np.linalg.norm(x, axis=1, keepdims=True).clip(1e-6)  # noqa: E731
with np.load(ways) as z:
    first = dict(zip(map(str, z["pictures"]), unit(z["photo"].astype(np.float32) + z["alone"].astype(np.float32)), strict=True))
second = dict(zip(held_by(grey)["ways"], vectors(grey, WAY, "ways"), strict=True))
pictures, table = sorted(set(first) & set(second)), []
for name, folders in (("colour", [colour]), ("grey", [grey]), ("pair", [colour, grey])):
    model, how, _ = arm(folders, few_of(grey))
    for n in pictures:
        x = dict(colour=first[n], grey=second[n], pair=np.stack([first[n], second[n]]))[name]
        find, _, ground = Path(n).stem.rpartition("-")
        table.append(dict(arm=name, find=find, ground=ground, species=truth[find], named=best(seen(model, how, x)[0])))
    for ground in ("own", "other", "unseen", "grey"):
        mine = [r for r in table if (r["arm"], r["ground"]) == (name, ground)]
        if mine:
            print(name, ground, sum(r["species"] == r["named"] for r in mine), "of", len(mine))
write("results/E018/grounds-pair.csv", table)
