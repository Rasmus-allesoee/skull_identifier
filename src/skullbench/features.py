"""Embed a locked image set as photographed and on black. Resumes from finished skulls.

python -m skullbench.features ENCODER SET [THREADS] [rgb | ends]
The word ends embeds a close-up of each end of the crop, in a file of its own.
Vectors stay in runs/features and are refused when the weights or the set have changed.
"""

import json
import sys
from pathlib import Path

from skullbench import sets
from skullbench.masks import on_black
from skullid.crop import closeups
from skullid.encoders import SPECS, Encoder

OUT = Path("runs/features")
WEIGHTS = {k: Path("runs/weights") / (k + ".onnx") for k in SPECS}
WEIGHTS["dinov2-s"] = Path("runs/E006/dinov2.onnx")
INPUTS = ("rgb", "black")
ENDS = ("end1", "end2")
# The locked sets, oldest first. Only the first one trains anything.
BANK = "naturalis-palatal-images-v1"
PANEL = "independent-palatal-v1"
CONFIRM = "confirm-fox-squirrel-v1"
FRESH = "fresh-palatal-v1"
# Thirty northern European mammals, photographs only. The confirmation sets came later.
NORTH = "north-references-v1"
NORTH_TEST = "north-confirmation-v1"
STRANGERS = "strangers-tuning-v1"
STRANGERS_TEST = "strangers-confirmation-v1"
# Many finds per species, and mammals that teach what is not on the list.
DEEP = "deep-references-v1"
DEEP_TEST = "deep-confirmation-v1"
OUTSIDE = "outside-references-v1"
OUTSIDE_TEST = "outside-confirmation-v1"
# Skulls from below, above and the side. Rows carry view, and earlier sets show palates only.
VIEWS = "views-references-v1"
VIEWS_TEST = "views-confirmation-v1"
VIEWS_MUSEUM = "views-museum-v1"
VIEWS_OUTSIDE = "views-outside-v1"
VIEWS_STRANGERS = "views-strangers-v1"


def lock_of(name):
    return (sets.LOCKS / (name + ".sha256")).read_text().strip()


def cache(encoder, name, ends=False):
    return OUT / f"{encoder}.{name}{'.ends' if ends else ''}.jsonl"


def vectors(encoder, name, ends=False):
    """Finished features of one set as {key: {input: vector}}, or fail if stale."""
    head, *lines = map(json.loads, cache(encoder, name, ends).read_text().splitlines())
    if head != dict(model=SPECS[encoder].sha, set=lock_of(name)):
        raise ValueError("Stale features")
    return {x["key"]: {m: x[m] for m in INPUTS + ENDS if m in x} for x in lines}


def pictures(crop, mask, wanted):
    """The images to embed for one skull."""
    if tuple(wanted) == ENDS:
        return dict(zip(ENDS, closeups(crop), strict=True))
    return {m: crop if m == "rgb" else on_black(crop, mask) for m in wanted}


if __name__ == "__main__":
    encoder, name = sys.argv[1:3]
    ends = sys.argv[4:] == ["ends"]
    wanted = ENDS if ends else sys.argv[4:] or INPUTS
    records, crops, masks = sets.load(name)
    path = cache(encoder, name, ends)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(dict(model=SPECS[encoder].sha, set=lock_of(name))) + "\n")
    done = vectors(encoder, name, ends)
    encode = Encoder(encoder, WEIGHTS[encoder], int(sys.argv[3]) if sys.argv[3:] else 2)
    with path.open("a") as f:
        for r in records:
            k = r["key"]
            if k not in done:
                images = pictures(crops[k], masks.get(k), wanted)
                row = dict(key=k) | {m: encode(im) for m, im in images.items()}
                f.write(json.dumps(row) + "\n")
                f.flush()
    print(encoder, name, len(vectors(encoder, name, ends)), "skulls")
