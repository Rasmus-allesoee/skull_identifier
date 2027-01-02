"""Ways of looking at one skull, as it lies there or cut out on grey, in colour or with the colour taken out.

A model says which of them it learned with. The outline of the skull comes from skullid.outline.
"""

import numpy as np
from PIL import Image, ImageOps

from skullid.crop import closeups

SURE = 0.12  # share of half-transparent pixels in an outline above which it is not believed
AGREE = 0.9  # overlap of the second best of three models with their vote


def largest(mask):
    """The biggest connected thing in a mask, without holes that light shines through by mistake."""
    from scipy import ndimage as nd

    marks, count = nd.label(mask)
    if not count:
        return mask
    size = np.bincount(marks.ravel())
    size[0] = 0
    return marks == size.argmax()


def outline(alpha):
    """What an outline is worth: share of the crop, share of it that is unsure, and share in its biggest piece."""
    a = np.asarray(alpha, np.float32) / 255
    solid = a > 0.5
    if not solid.any():
        return dict(area=0.0, unsure=1.0, biggest=0.0)
    return dict(
        area=float(solid.mean()),
        unsure=float(((a > 0.15) & (a < 0.85)).sum() / max((a > 0.15).sum(), 1)),
        biggest=float(largest(solid).sum() / solid.sum()),
    )


def usable(row):
    """An outline good enough to look at the skull alone. Looser than for teaching, since the photograph is seen as well."""
    sure = float(row["unsure"]) < 2 * SURE and float(row.get("agree", 1)) > AGREE - 0.1
    return sure and 0.05 < float(row["area"]) < 0.97


def greyed(im):
    return ImageOps.grayscale(im).convert("RGB")


def levelled(im, alpha=None, mix=(0.5, 0.4, 0.1), low=0.08, high=0.92):
    """A grey picture in which every skull has the same darkest and brightest tones.

    Museum skulls glow yellow under old lamps and finds are grey, so colour alone tells the two apart, and with them the
    species that only museums have. The tones are measured on the skull when its outline is known. mix says how much each
    colour counts.
    """
    x = np.asarray(im.convert("RGB"), np.float32) @ np.float32(mix)
    some = x
    if alpha is not None:
        alpha = (
            alpha if alpha.size == im.size else alpha.resize(im.size, Image.Resampling.BILINEAR)
        )
        some = x[np.asarray(alpha) > 200]
        some = some if some.size > 200 else x
    dark, bright = np.quantile(some, [0.02, 0.98])
    x = 255 * low + (x - dark) * 255 * (high - low) / max(bright - dark, 25.0)
    return Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).convert("RGB")


def alone(im, alpha, colour=(128, 128, 128)):
    """The skull on one flat colour, cut close, as the identifier would look at it. The colour also fills the bars."""
    alpha = alpha if alpha.size == im.size else alpha.resize(im.size, Image.Resampling.BILINEAR)
    box = alpha.point(lambda v: 255 * (v > 128)).getbbox()
    if box is None:
        return im
    pad = 0.04 * max(box[2] - box[0], box[3] - box[1])
    box = (
        max(int(box[0] - pad), 0), max(int(box[1] - pad), 0),
        min(int(box[2] + pad), im.width), min(int(box[3] + pad), im.height),
    )  # fmt: skip
    return Image.composite(im, Image.new("RGB", im.size, colour), alpha).crop(box)


def views(im, alpha, colour=(128, 128, 128)):
    """The skull alone, whole and from both ends, each as a square."""
    im = alone(im, alpha, colour)
    out = []
    for part in (im, *closeups(im)):
        field = Image.new("RGB", (max(part.size),) * 2, colour)
        field.paste(part, tuple((max(part.size) - v) // 2 for v in part.size))
        out.append(field)
    return out


def windows(im, alpha=None, share=0.4, many=4, colour=(128, 128, 128)):
    """Squares along the long side of the skull, close enough to show single teeth. Of the skull alone when its outline is known."""
    im = im if alpha is None else alone(im, alpha, colour)
    side, long = min(max(int(share * max(im.size)), min(im.size)), max(im.size)), max(im.size)
    out = []
    for i in range(many):
        at = round(i * (long - side) / (many - 1))
        box = (
            (at, 0, at + side, im.height)
            if im.width >= im.height
            else (0, at, im.width, at + side)
        )
        out.append(im.crop(box))
    return out


class Look:
    """One way of looking. Gives the whole skull and both ends.

    alone cuts the skull out when its outline is known, and grey takes the colour out and lets the outline set the tones.
    Without ends only the whole skull is given, which takes a third of the time.
    """

    def __init__(self, alone=False, grey=False, ends=True):
        self.alone, self.grey, self.ends = alone, grey, ends

    def __call__(self, im, alpha=None):
        im = levelled(im, alpha) if self.grey else im
        found = views(im, alpha) if self.alone and alpha is not None else [im, *closeups(im)]
        return found if self.ends else found[:1]
