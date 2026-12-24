"""Look for locked photographs that also teach, by the vectors of one run.

twins17.py FOLDER VECTORS [N] lists the closest pairs and draws them. Finders and records were already kept apart, but one person may have posted a
skull under two names, or two people the same one. A pair is only a suspicion until somebody looks.
"""

import io
import json
import sys
from pathlib import Path

import numpy as np
from leads17 import OUT
from PIL import Image

from skullbench import sets
from skullbench.look import sheet
from skullbench.photos import HOSTS, fetch, index, read


def unit(x):
    x = x.astype(np.float32)
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def picture(name, places, where):
    """A photograph from the local archives, or a small copy from iNaturalist."""
    if name in where:
        return Image.open(io.BytesIO(read(where[name])))
    r = places[Path(name).stem]
    (_, data), = fetch([dict(r, url=HOSTS[r["host"]].format(size="small", **r))], "small", threads=1)
    return Image.open(io.BytesIO(data)) if data else Image.new("RGB", (32, 32))


if __name__ == "__main__":
    folder, stem, n = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if sys.argv[3:] else 48
    from teach17 import TABLE

    from skullbench.common import rows

    known = {r["name"]: r for r in rows(TABLE)}
    names, later = (json.loads((folder / f).read_text()) for f in ("names.json", "later.json"))
    x, y = unit(np.load(folder / f"{stem}.npy")), unit(np.load(folder / f"{stem}-later.npy"))
    teach = [i for i, k in enumerate(names) if k in known]
    near = y @ x[teach].T
    truth = {f"{s}/{r['key']}.jpg": r["label"] for s in sorted({k.split("/")[0] for k in later}) for r in sets.records_of(s)}
    best = near.max(1)
    print("closest teaching photograph", {q: round(float(np.quantile(best, q)), 3) for q in (0.5, 0.9, 0.99, 1)})
    where = index(OUT / "upload/bank") | index(OUT / "upload/unseen") | index(OUT / "museum-crops")
    places = {r["id"]: r for r in rows(OUT / "upload/finds/finds-picks.csv")}
    pairs = []
    for i in np.argsort(-best)[:n]:
        j = teach[int(near[i].argmax())]
        print(f"{best[i]:.3f} {later[i]:44} {truth[later[i]]:26} {names[j]:40} {known[names[j]]['label']}")
        pairs += [(picture(k, places, where), (0, 0, 0, 0)) for k in (later[i], names[j])]
    sheet(pairs, 12, 150).save(OUT / "look/twins.jpg", quality=88)
