"""The recipe of E016 on the development split of E017, next to its quick version in skullbench.wide.

Needs torch. Finders in folds 0 to 2 are tested, everybody else teaches, and the test of E016 takes no part.
"""

import json
import sys
from pathlib import Path

import numpy as np

E016 = Path(__file__).resolve().parent.parent / "E016-views"
sys.path.insert(0, str(E016))

from skullbench import sides, wide  # noqa: E402
from skullid.species import SPECIES, family  # noqa: E402

CHECKED = (0, 1, 2)
APART = ("naturalis-palatal-images-v1", "north-references-v1")  # Photos loads these by itself

if __name__ == "__main__":
    setting = json.loads((E016 / "frozen.json").read_text())
    listed = [s for s in setting["references"] if s not in APART]
    data = sides.Photos("bioclip2", set(SPECIES), listed, setting["outside"])
    names, families = sorted(SPECIES), {k: family(k) for k in SPECIES}
    held = np.isin(data.folds, CHECKED)
    check = held & (data.worlds == "finds")
    extra = ~np.isin([sides.fold(r) for r in data.strangers], CHECKED)
    truth, views, x = data.labels[check], data.sides[check], data.x[check]

    fitted = sides.adopted(sides.prepare(data, ~held, "side", extra=extra), setting, tuple(setting["split_among"]))
    shipped = np.array(names)[sides.by_species(fitted, sides.scores(fitted, x), names).argmax(1)]

    taught = [r for r, e in zip(data.strangers, extra, strict=True) if e]
    quick = wide.fit(
        np.concatenate([data.x[~held], data.stranger_x[extra]]),
        [*data.labels[~held], *(r["label"] for r in taught)],
        [*data.sides[~held], *(r["view"] for r in taught)],
        [*data.worlds[~held], *("finds" for _ in taught)],
    )
    fast = np.array(names)[wide.named(quick, wide.scores(quick, x), names)[0].argmax(1)]
    for name, guess in (("E016", shipped), ("quick", fast)):
        print(name, {k: round(v, 4) for k, v in wide.tally(truth, views, guess, families).items()}, "of", len(truth))
    print("same answer", round(float((shipped == fast).mean()), 3))
