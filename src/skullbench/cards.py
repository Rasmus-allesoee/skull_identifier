"""Find the skull among the cards, rulers and loose jaws of a museum photograph. Needs scipy.

The proposer of skullid follows whatever stands out. On a museum table that is the card with the species name on
it, and an encoder that may read the name learns nothing about the skull. So the photograph is cut into the
things that lie on its ground, a small picker chooses the cranium and everything else is painted over.
"""

import numpy as np
from PIL import Image

LONG = 640  # pixels on the long side while looking for things
FEWEST = 0.045  # shortest long side of a thing, as a share of the photograph
MOST = 9
MARGIN = 0.06
SURE = 0.8  # chance of being a cranium below which the photograph is left out


def ground(a):
    """Colour of the cloth or paper, as the commonest of coarse colours that is not a white card."""
    coarse = (a // 16).reshape(-1, 3)
    codes = coarse[:, 0] * 256 + coarse[:, 1] * 16 + coarse[:, 2]
    count, all16 = np.bincount(codes, minlength=4096), np.arange(4096)
    count[np.minimum(np.minimum(all16 // 256, all16 // 16 % 16), all16 % 16) >= 10] = 0
    return np.median(a.reshape(-1, 3)[codes == count.argmax()], 0)


def things(im):
    """What lies on the ground, largest first, with a map of marks at reduced size and its scale."""
    from scipy import ndimage as nd

    small = im.copy()
    small.thumbnail((LONG, LONG), Image.Resampling.BILINEAR)
    a = np.asarray(small, np.int32)
    base = ground(a)
    dark = base.max() < 60
    # Cloth is even, so little is needed to stand out. Paper has light lines that are wiped away.
    solid = np.abs(a - base).max(2) > (38 if dark else 45)
    solid = nd.binary_opening(solid, np.ones((2, 2) if dark else (6, 6)))
    solid = nd.binary_closing(solid, np.ones((3, 3)))
    # Holes are filled thing by thing. Rulers along two edges would swallow all that lies between.
    marks, _ = nd.label(solid, np.ones((3, 3)))
    found = []
    for i, (ys, xs) in enumerate(nd.find_objects(marks), 1):
        h, w = ys.stop - ys.start, xs.stop - xs.start
        if max(h, w) < FEWEST * max(marks.shape):
            continue
        if max(h / marks.shape[0], w / marks.shape[1]) > 0.93:
            continue  # rulers and the edge of the table
        mine = nd.binary_fill_holes(marks[ys, xs] == i)
        inside = a[ys, xs][mine]
        found.append(
            dict(
                mark=i,
                box=[xs.start, ys.start, xs.stop, ys.stop],
                area=int(mine.sum()),
                fill=float(mine.mean()),
                colour=float(np.ptp(inside, axis=1).mean()),
                white=float((inside.mean(1) > 170).mean()),
            )
        )
    found.sort(key=lambda r: -r["area"])
    return found[:MOST], marks, small.width / im.width, base


def card(thing):
    """Cards, boxes and stickers are flat, full and pale. They never need a closer look."""
    return thing["fill"] > 0.88 and (thing["white"] > 0.45 or thing["colour"] < 18)


def around(im, box, scale):
    """A box at reduced size as a box on the photograph, with a margin."""
    x0, y0, x1, y1 = (v / scale for v in box)
    pad = MARGIN * max(x1 - x0, y1 - y0)
    four = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height)
    return [int(v) for v in four]


def alone(im, marks, mark, box, base):
    """The crop of one thing, with everything else in it painted in the colour of the ground."""
    from scipy import ndimage as nd

    others = (marks > 0) & (marks != mark)
    others = nd.binary_dilation(others, iterations=2) & (marks != mark)
    hide = Image.fromarray(others.astype(np.uint8) * 255)
    im = im.copy()
    im.paste(
        tuple(int(v) for v in base), (0, 0), hide.resize(im.size, Image.Resampling.NEAREST)
    )
    return im.crop(box)


def pieces(im):
    """(crop, box) of everything that could be bone."""
    found, marks, scale, base = things(im)
    for r in found:
        if not card(r):
            box = around(im, r["box"], scale)
            yield alone(im, marks, r["mark"], box, base), box


def cranium(im, encoder, picker):
    """(crop, box, chance) of the likeliest cranium, or None when nothing is likely enough."""
    best = None
    for crop, box in pieces(im):
        x = np.asarray(encoder(crop), np.float32)
        chance = float(1 / (1 + np.exp(-(x @ picker["w"] / np.linalg.norm(x) + picker["b"]))))
        if best is None or chance > best[2]:
            best = crop, box, chance
    return best if best and best[2] >= SURE else None


def on_green(im):
    """Box of the cranium on the green cloth of the Cowan collection in Vancouver, or None.

    Colour card, ruler, box and jaw always lie in the same places there, so the biggest bone-coloured thing between
    them that is longer than wide is the skull.
    """
    from scipy import ndimage as nd

    small = im.copy()
    small.thumbnail((800, 800))
    r, g, b = np.moveaxis(np.asarray(small, np.float32), 2, 0)
    bone = nd.binary_opening((r > g - 6) & (r > b + 4) & (r > 55), np.ones((3, 3)))
    h, w = bone.shape
    marks, _ = nd.label(bone)
    best = None
    for i, (ys, xs) in enumerate(nd.find_objects(marks), 1):
        wide, tall = xs.stop - xs.start, ys.stop - ys.start
        middle = (xs.start + xs.stop) / 2 / w, (ys.start + ys.stop) / 2 / h
        if (
            not (0.4 < middle[0] < 0.95 and 0.2 < middle[1] < 0.85)
            or tall < 0.15 * h
            or wide > 0.95 * tall
        ):
            continue
        mine = marks[ys, xs] == i
        if not 0.45 < nd.binary_fill_holes(mine).mean() < 0.9:
            continue  # cards are fuller and jaws emptier than a skull
        if best is None or mine.sum() > best[0]:
            best = mine.sum(), (xs.start, ys.start, xs.stop, ys.stop)
    if best is None:
        return None
    x0, y0, x1, y1 = (v * im.width / small.width for v in best[1])
    pad = 0.04 * max(x1 - x0, y1 - y0)
    return [
        int(max(x0 - pad, 0)),
        int(max(y0 - pad, 0)),
        int(min(x1 + pad, im.width)),
        int(min(y1 + pad, im.height)),
    ]


def on_black(im, long=900):
    """(crop, box) of the biggest bone-coloured thing on black cloth, or None on any other ground.

    Even black needs no model. On studio photographs of the Smithsonian, Harvard, Kansas and the Field Museum this box is the one BiRefNet draws.
    Scale bars, their figures and grey cards near the skull are painted black, so that they cannot tell where a photograph comes from. What lies
    within a few pixels of the skull stays, since it may be a loose tooth.
    """
    from scipy import ndimage as nd

    small = im.copy()
    small.thumbnail((long, long))
    a = np.asarray(small, np.int32)
    base = ground(a)
    if base.max() >= 60:
        return None
    stands_out = np.abs(a - base).max(2)
    solid = nd.binary_opening(stands_out > 38, np.ones((3, 3)))
    solid = nd.binary_closing(solid, np.ones((5, 5)))
    marks, _ = nd.label(solid, np.ones((3, 3)))
    best = None
    for i, (ys, xs) in enumerate(nd.find_objects(marks), 1):
        mine = marks[ys, xs] == i
        area = int(nd.binary_fill_holes(mine).sum())
        # Grey cards have no colour, and a lit stretch of cloth lies along the edge of the picture
        if area < 0.01 * solid.size or np.ptp(a[ys, xs][mine], axis=1).mean() < 15:
            continue
        full = area / mine.size
        if full > 0.93 or best and area <= best[0]:
            continue
        best = area, i, (xs.start, ys.start, xs.stop, ys.stop)
    if best is None:
        return None
    near = nd.binary_dilation(nd.binary_fill_holes(marks == best[1]), iterations=8)
    hide = (
        nd.binary_dilation((stands_out > 25) & ~near, iterations=2) & ~near
    )  # thin scale bars as well
    clean = im.copy()
    cover = Image.fromarray(hide.astype(np.uint8) * 255).resize(
        im.size, Image.Resampling.NEAREST
    )
    clean.paste(tuple(int(v) for v in base), (0, 0), cover)
    x0, y0, x1, y1 = (v * im.width / small.width for v in best[2])
    pad = 0.04 * max(x1 - x0, y1 - y0)
    box = [
        int(max(x0 - pad, 0)),
        int(max(y0 - pad, 0)),
        int(min(x1 + pad, im.width)),
        int(min(y1 + pad, im.height)),
    ]
    return clean.crop(box), box
