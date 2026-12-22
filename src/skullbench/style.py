"""Learn photographic style from synthetic renderings of Naturalis skulls, then suppress it.

python -m skullbench.style ENCODER [THREADS] [SET rgb] renders and embeds every Naturalis
skull on new grounds and in new light. Queries are never altered. All species get the same
treatment, so a rendered ground cannot point at a species.
"""

import json
import sys
from collections import defaultdict
from statistics import mean

import numpy as np
from PIL import Image, ImageFilter

from skullbench import sets
from skullbench.common import digest
from skullbench.features import BANK, INPUTS, OUT, WEIGHTS, lock_of, vectors
from skullbench.masks import binary
from skullid import whiten
from skullid.encoders import SPECS, Encoder
from skullid.whiten import unit

GRID = (0.01, 0.03, 0.1, 0.3, 0.6, 1.0)  # 1.0 only centres, so it is the control.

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


def path(encoder, name=BANK):
    middle = "" if name == BANK else name + "."
    return OUT / f"{encoder}.{middle}synthetic.json"


def museum(records):
    """Naturalis skulls of a set. Older sets hold nothing else and carry no kind."""
    return [r for r in records if r.get("kind", "naturalis") == "naturalis"]


def encode(encoder, threads, name=BANK, inputs=INPUTS):
    records, crops, masks = sets.load(name)
    records = museum(records)
    model = Encoder(encoder, WEIGHTS[encoder], threads)
    data = {}
    for r in records:
        k = r["key"]
        seed = int(digest("E012:" + k)[:8], 16)
        images = [render(crops[k], masks[k], s, seed + i) for i, s in enumerate(STYLES)]
        data[k] = {m: [model(im[m]) for im in images] for m in inputs}
    head = dict(model=SPECS[encoder].sha, set=lock_of(name), styles=STYLES)
    path(encoder, name).write_text(json.dumps(dict(head=head, data=data)))


def stacks(encoder, bank, name=BANK, inputs=INPUTS):
    """Skulls x (photograph + renderings) x features for each input, unit length."""
    stored = json.loads(path(encoder, name).read_text())
    head = dict(model=SPECS[encoder].sha, set=lock_of(name), styles=STYLES)
    if stored["head"] != json.loads(json.dumps(head)):
        raise ValueError("Stale features")
    plain = vectors(encoder, name)
    return {
        m: unit([[plain[r["key"]][m], *stored["data"][r["key"]][m]] for r in bank])
        for m in inputs
    }


def prototypes(model, views, labels):
    """Whitened class centres from skulls averaged over their renderings."""
    skulls = (
        whiten.apply(model, views.reshape(-1, views.shape[-1])).reshape(views.shape).mean(1)
    )
    names = sorted(set(labels))
    return names, whiten.unit(np.stack([skulls[labels == k].mean(0) for k in names]))


def recall(train, test, views, labels, shrinkage):
    """Fit on some Naturalis skulls and name the photographs of others. Hits by species."""
    model = whiten.fit(views[train], labels[train], shrinkage)
    names, centres = prototypes(model, views[train], labels[train])
    guess = np.argmax(whiten.apply(model, views[test][:, 0]) @ centres.T, 1)
    return labels[test], np.array(names)[guess] == labels[test]


def macro(truth, hit):
    return float(mean(hit[truth == k].mean() for k in sorted(set(truth))))


def choose(bank, views, labels):
    """Shrinkage with the best mean transfer between RMNH and ZMA. Ties go to more."""
    where = np.array([r["collection"] for r in bank])
    pairs = (("RMNH", "ZMA"), ("ZMA", "RMNH"))
    table = {
        s: mean(macro(*recall(where == a, where == b, views, labels, s)) for a, b in pairs)
        for s in GRID
    }
    return max(GRID, key=lambda s: (round(table[s], 4), s)), table


def suppressed(bank, others, views, plain, labels, shrinkage):
    """Whitened vectors for references and for any other skulls, fitted on the bank alone."""
    model = whiten.fit(views, labels, shrinkage)
    refs = whiten.apply(model, views.reshape(-1, views.shape[-1])).reshape(views.shape).mean(1)
    fresh = whiten.apply(model, [plain[r["key"]] for r in others])
    keys = [r["key"] for r in bank + others]
    return dict(zip(keys, refs.tolist() + fresh.tolist(), strict=True))


def leave_one_out(views, labels, shrinkage):
    hits = defaultdict(list)
    index = np.arange(len(labels))
    for i in index:
        _, hit = recall(index != i, index == i, views, labels, shrinkage)
        hits[labels[i]].append(bool(hit[0]))
    return hits


if __name__ == "__main__":
    encode(
        sys.argv[1],
        int(sys.argv[2]) if sys.argv[2:] else 2,
        *sys.argv[3:4],
        sys.argv[4:] or INPUTS,
    )
