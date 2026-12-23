"""Why did the owner's cut-out skulls get worse? A diagnosis, not a choice.

own15.py [--write]. Every cut-out is put on plain backgrounds and named by the E014 model, the
E014 recipe on the new references and the frozen setting. Images and lengths stay in runs/.
"""

import json
import sys

import numpy as np
from confirm15 import arms
from mix15 import RESULTS
from own14 import OWN
from PIL import Image, ImageChops

from skullbench.common import write
from skullbench.north import THIRTY as SPECIES
from skullid.identify import Identifier, answer

GROUNDS = dict(black=(0, 0, 0), grey=(128, 128, 128), white=(255, 255, 255), earth=(96, 78, 58))


def on(im, colour):
    """The cut-out lies on exact black, so everything exactly black is background."""
    if colour == (0, 0, 0):
        return im
    empty = im.convert("RGB")
    dark = ImageChops.lighter(ImageChops.lighter(*empty.split()[:2]), empty.split()[2])
    mask = dark.point(lambda v: 255 * (v == 0))
    return Image.composite(Image.new("RGB", im.size, colour), empty, mask)


if __name__ == "__main__":
    models, identifier, table = arms()[0], Identifier(), []
    records = [r for r in json.loads((OWN / "records.json").read_text()) if r["label"] in SPECIES]
    for r in records:
        with Image.open(OWN / f"{r['key']}-cutout.png") as im:
            cut = im.convert("RGB")
        for ground, colour in GROUNDS.items():
            vector = identifier.vector(on(cut, colour))
            for arm, (model, how) in list(models.items())[:3]:
                for length, mm in (("none", None), ("exact", r["length_mm"])):
                    guess = answer(model, how, vector, mm).species[0][0]
                    row = dict(skull=r["key"], background=ground, arm=arm, length=length)
                    table.append(row | dict(truth=r["label"], guess=guess, hit=int(guess == r["label"])))
    for ground in GROUNDS:
        for arm in list(models)[:3]:
            hits = [np.sum([r["hit"] for r in table if (r["background"], r["arm"], r["length"]) ==
                            (ground, arm, n)]) for n in ("none", "exact")]
            print(f"{ground:6} {arm:10} without length {hits[0]} with {hits[1]} of {len(records)}")
    if "--write" in sys.argv:
        write(RESULTS / "own-backgrounds.csv", table)
