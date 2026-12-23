"""Fit the recipe again on vectors that a run brought back, with other teaching photographs. Needs torch.

score17.py FOLDER VECTORS [WORLD...] writes check-VECTORS[-without-WORLD].npz beside them. Unreviewed photographs of the named worlds do not
teach. A photograph that is no longer in the teaching table is left out, so faulty crops of an earlier run do no harm.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from teach17 import TABLE

from skullbench import wide
from skullbench.common import rows
from skullid.species import SPECIES

if __name__ == "__main__":
    folder, stem, *without = sys.argv[1:]
    folder, start = Path(folder), time.time()
    names, known = json.loads((folder / "names.json").read_text()), {r["name"]: r for r in rows(TABLE)}
    x = np.load(folder / f"{stem}.npy").astype(np.float32)
    there = [i for i, n in enumerate(names) if n in known]
    table = [known[names[i]] for i in there]
    x = x[there]
    use = wide.share(table, 200, without) & np.array([r["role"] == "teach" for r in table])
    column = lambda k: np.array([r[k] for r in table])  # noqa: E731
    label, view, world, trust = column("label"), column("view"), column("world"), column("trust").astype(float)
    print(len(names), "vectors", len(there), "in the table", int(use.sum()), "teach")
    fitted = wide.fit(x[use], label[use], view[use], world[use], trust[use])
    check = np.flatnonzero(column("role") == "check")
    inside, outside = wide.named(fitted, wide.scores(fitted, x[check]), sorted(SPECIES))
    out = folder / f"check-{'-without-'.join([stem, *without])}.npz"
    np.savez(out, rows=np.array(there)[check], inside=inside, outside=outside)
    finds = (world[check] == "finds") & np.isin(label[check], sorted(SPECIES))
    guess = np.array(sorted(SPECIES))[inside.argmax(1)]
    score = wide.tally(label[check][finds], view[check][finds], guess[finds], {r["label"]: r["family"] for r in table})
    print(out.name, {k: round(v, 4) for k, v in score.items()}, round(time.time() - start), "s")
