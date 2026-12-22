"""Secondary view: recall with one, two or eight Naturalis references per species, RGB."""

from collections import defaultdict
from multiprocessing import Pool

from score12 import RESULTS, cells, predict, top

from skullbench import sets
from skullbench.common import write
from skullbench.features import BANK, PANEL, vectors
from skullid.encoders import SPECS


def score(job):
    encoder, depth = job
    bank, panel = sets.load(BANK)[0], sets.load(PANEL)[0]
    features = vectors(encoder, BANK) | vectors(encoder, PANEL)
    found = predict(bank, panel, features, "naturalis", methods=("rgb",), depth=depth)
    rows = [dict(kind=r["kind"], truth=r["label"], guess=top(d), hit=d[r["label"]]) for _, r, d in found]
    out = defaultdict(float)
    for (kind, _), v in cells(rows).items():
        if kind == "collection":
            out["museums"] += sum(v) / len(v) / 4
    foxes = cells(rows)["field", "Vulpes vulpes"]
    return dict(encoder=encoder, depth=depth) | out | dict(finder_fox=sum(foxes) / len(foxes))


if __name__ == "__main__":
    with Pool(3) as pool:
        rows = pool.map(score, [(e, d) for e in SPECS for d in (8, 1, 2)], chunksize=1)
    rows.sort(key=lambda r: (list(SPECS).index(r["encoder"]), r["depth"]))
    for r in rows:
        print(*(round(v, 3) if isinstance(v, float) else v for v in r.values()))
    write(RESULTS / "depth.csv", rows)
