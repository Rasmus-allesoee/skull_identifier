"""Synthetic reference styles: every Naturalis skull on new grounds and in new light.

synth12.py ENCODER [THREADS]. Queries are never altered. All ten species get the same
treatment, so a rendered ground cannot point at a species.
"""

import json
import sys

import numpy as np
from encode12 import BANK, INPUTS, OUT, WEIGHTS, lock_of, vectors
from PIL import Image, ImageFilter

from skullbench import sets
from skullbench.common import digest
from skullbench.masks import binary
from skullid.encoders import SPECS, Encoder
from skullid.whiten import unit

# Ground colour, ground texture, then skull brightness, contrast and red-blue tint.
STYLES = dict(
    grey=((120, 120, 118), 4, 1.05, 0.9, 1.0),
    white=((226, 224, 218), 3, 1.25, 1.0, 0.95),
    grass=((86, 108, 52), 34, 1.15, 1.1, 0.92),
    soil=((112, 88, 62), 34, 0.85, 1.15, 1.1),
)


def ground(size, colour, texture, seed):
    """Smooth coloured noise at two scales, enough to look unlike studio black."""
    rng = np.random.default_rng(seed)
    w, h = size
    total = np.zeros((h, w))
    for step in (max(w, h) // 60 + 1, max(w, h) // 12 + 1):
        small = rng.normal(size=(h // step + 2, w // step + 2)).astype(np.float32)
        layer = Image.fromarray(small).resize(size, Image.Resampling.BICUBIC)
        total += np.asarray(layer)
    out = np.array(colour) + texture * total[..., None] * 0.7
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def light(im, brightness, contrast, tint):
    a = np.asarray(im, dtype=np.float32)
    a = ((a - 110) * contrast + 110) * brightness * np.array([tint, 1, 1 / tint])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def render(im, mask, name, seed):
    """RGB on a new ground, and the same relit skull on black."""
    colour, texture, *tone = STYLES[name]
    skull, soft = light(im, *tone), binary(mask).filter(ImageFilter.GaussianBlur(1))
    rgb = Image.composite(skull, ground(im.size, colour, texture, seed), soft)
    black = Image.composite(skull, Image.new("RGB", im.size), binary(mask))
    return dict(rgb=rgb, black=black)


def path(encoder):
    return OUT / "vectors" / f"{encoder}.synthetic.json"


def encode(encoder, threads):
    records, crops, masks = sets.load(BANK)
    model = Encoder(encoder, WEIGHTS[encoder], threads)
    data = {}
    for r in records:
        k = r["key"]
        seed = int(digest("E012:" + k)[:8], 16)
        images = [render(crops[k], masks[k], s, seed + i) for i, s in enumerate(STYLES)]
        data[k] = {m: [model(im[m]) for im in images] for m in INPUTS}
    head = dict(model=SPECS[encoder].sha, set=lock_of(BANK), styles=STYLES)
    path(encoder).write_text(json.dumps(dict(head=head, data=data)))


def stacks(encoder, bank):
    """Skulls x (photograph + renderings) x features for each input, unit length."""
    stored = json.loads(path(encoder).read_text())
    head = dict(model=SPECS[encoder].sha, set=lock_of(BANK), styles=STYLES)
    if stored["head"] != json.loads(json.dumps(head)):
        raise ValueError("Stale features")
    plain = vectors(encoder, BANK)
    return {
        m: unit([[plain[r["key"]][m], *stored["data"][r["key"]][m]] for r in bank]) for m in INPUTS
    }


if __name__ == "__main__":
    encode(sys.argv[1], int(sys.argv[2]) if sys.argv[2:] else 2)
