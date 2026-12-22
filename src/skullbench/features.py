"""Embed a locked image set as photographed and on black. Resumes from finished skulls.

python -m skullbench.features ENCODER SET [THREADS] [rgb]
Vectors stay in runs/features and are refused when the weights or the set have changed.
"""

import json
import sys
from pathlib import Path

from skullbench import sets
from skullbench.masks import on_black
from skullid.encoders import SPECS, Encoder

OUT = Path("runs/features")
WEIGHTS = {k: Path("runs/weights") / (k + ".onnx") for k in SPECS}
WEIGHTS["dinov2-s"] = Path("runs/E006/dinov2.onnx")
INPUTS = ("rgb", "black")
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


def lock_of(name):
    return (sets.LOCKS / (name + ".sha256")).read_text().strip()


def cache(encoder, name):
    return OUT / f"{encoder}.{name}.jsonl"


def vectors(encoder, name):
    """Finished features of one set as {key: {input: vector}}, or fail if stale."""
    head, *lines = map(json.loads, cache(encoder, name).read_text().splitlines())
    if head != dict(model=SPECS[encoder].sha, set=lock_of(name)):
        raise ValueError("Stale features")
    return {x["key"]: {m: x[m] for m in INPUTS if m in x} for x in lines}


if __name__ == "__main__":
    encoder, name = sys.argv[1:3]
    records, crops, masks = sets.load(name)
    path = cache(encoder, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(dict(model=SPECS[encoder].sha, set=lock_of(name))) + "\n")
    done = vectors(encoder, name)
    encode = Encoder(encoder, WEIGHTS[encoder], int(sys.argv[3]) if sys.argv[3:] else 2)
    wanted = sys.argv[4:] or INPUTS
    with path.open("a") as f:
        for r in records:
            k = r["key"]
            if k not in done:
                images = dict(rgb=crops[k], black=on_black(crops[k], masks[k]))
                row = dict(key=k) | {m: encode(images[m]) for m in wanted}
                f.write(json.dumps(row) + "\n")
                f.flush()
    print(encoder, name, len(vectors(encoder, name)), "skulls")
