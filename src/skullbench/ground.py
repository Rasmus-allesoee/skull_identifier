"""Lay a skull on another ground while an encoder learns, a new one every time it is drawn. Needs only Pillow.

The outline of every skull and the empty grounds of finds are made once and stored small. Two things follow from that. No
ground stands for a species, because any skull may lie on any of them. And a skull that was cut out the same way looks alike
whether a museum or a finder photographed it, which skullbench.paste needs a good deal of work for.
"""

import io

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat

from skullbench.paste import warp
from skullid.crop import CLOSE, closeups

WAYS = ("own", "plain", "other")
SURE = 0.12  # share of half-transparent pixels in an outline above which it is not believed
AREA = (0.1, 0.9)  # share of the crop that a skull covers
AGREE = 0.9  # overlap of the second best of three models with their vote
LEAST = 0.15  # share of a close-up that the skull must fill
ONE = 0.8  # share of an outline in its biggest piece, or it may hold leaves and other bones


def stem(name):
    """The name under which the outline and the empty ground of a photograph are stored."""
    return name.rsplit(".", 1)[0].replace("/", "_")


def outline(alpha):
    """What an outline is worth: share of the crop, share of it that is unsure, and share in its biggest piece."""
    from skullbench.paste import largest

    a = np.asarray(alpha, np.float32) / 255
    solid = a > 0.5
    if not solid.any():
        return dict(area=0.0, unsure=1.0, biggest=0.0)
    return dict(
        area=float(solid.mean()),
        unsure=float(((a > 0.15) & (a < 0.85)).sum() / max((a > 0.15).sum(), 1)),
        biggest=float(largest(solid).sum() / solid.sum()),
    )


def believed(row):
    """An outline that may replace the photograph's own ground."""
    return (
        AREA[0] < float(row["area"]) < AREA[1]
        and float(row["unsure"]) < SURE
        and float(row["biggest"]) > ONE
        and float(row.get("agree", 1)) > AGREE
    )


def usable(row):
    """An outline good enough to look at the skull alone. Looser than for teaching, since the photograph is seen as well."""
    sure = float(row["unsure"]) < 2 * SURE and float(row.get("agree", 1)) > AGREE - 0.1
    return sure and 0.05 < float(row["area"]) < 0.97


def tint(im, alpha):
    """Mean and spread of the skull's colour, three numbers and one."""
    a = np.asarray(im, np.float32)[np.asarray(alpha) > 128]
    return [*a.mean(0).round(1).tolist(), round(float(a.std()), 1)]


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


def reshot(im, alpha, rng):
    """levelled() as it varies from one photographer to another, sometimes with as few pixels as a museum's crops have."""
    if rng.random() < 0.5:
        im = im.copy()
        im.thumbnail((int(rng.uniform(200, 500)),) * 2, Image.Resampling.BICUBIC)
    mix = rng.dirichlet((3.0, 3.0, 1.0))
    return levelled(im, alpha, mix, rng.uniform(0.0, 0.2), rng.uniform(0.75, 1.0))


def quiet(size, rng):
    """An even ground of any quiet colour, sometimes with squares as on cutting mats. Lit from one side."""
    way = rng.random()
    if way < 0.3:
        base = np.full(3, rng.uniform(0, 30))
    elif way < 0.5:
        base = np.full(3, rng.uniform(215, 255))
    elif way < 0.7:
        base = np.full(3, rng.uniform(60, 200))
    else:
        base = rng.uniform(20, 230) + rng.uniform(-45, 45, 3)
    base = np.clip(base, 0, 255)
    out = Image.new("RGB", size, tuple(int(v) for v in base))
    if rng.random() < 0.5:
        light = Image.linear_gradient("L").rotate(rng.uniform(0, 360)).crop((40, 40, 216, 216))
        other = Image.new("RGB", size, tuple(int(v * rng.uniform(0.6, 1)) for v in base))
        out = Image.composite(out, other, light.resize(size))
    if rng.random() < 0.12:
        draw, step = ImageDraw.Draw(out), int(rng.integers(10, 40))
        line = tuple(int(np.clip(v + rng.uniform(-60, 60), 0, 255)) for v in base)
        for x in range(0, size[0], step):
            draw.line([(x, 0), (x, size[1])], line)
        for y in range(0, size[1], step):
            draw.line([(0, y), (size[0], y)], line)
    return out


def piece(ground, size, rng):
    """A random part of an empty ground, turned and stretched over the picture."""
    w, h = ground.size
    share = rng.uniform(0.6, 1)
    scale = min(w / size[0], h / size[1]) * share
    a, b = max(int(size[0] * scale), 8), max(int(size[1] * scale), 8)
    x, y = int(rng.integers(0, w - a + 1)), int(rng.integers(0, h - b + 1))
    out = ground.resize(size, Image.Resampling.BICUBIC, (x, y, x + a, y + b))
    out = ImageOps.mirror(out) if rng.random() < 0.5 else out
    return ImageOps.flip(out) if rng.random() < 0.5 else out


def dyed(skull, own, wanted, strength):
    """Skull with colour and contrast moved towards those of the skull that lay on the ground before."""
    gain = np.clip(wanted[3] / max(own[3], 1), 0.6, 1.6) ** strength
    table = []
    for c in range(3):
        level = own[c] + (wanted[c] - own[c]) * strength
        table += [int(np.clip(level + (v - own[c]) * gain, 0, 255)) for v in range(256)]
    return skull.point(table)


def laid(skull, alpha, ground, rng):
    """The skull over a ground of the same size, most often with a soft shadow."""
    if rng.random() < 0.7:
        long = max(skull.size)
        reach = long * rng.uniform(0.01, 0.04)
        turn, far = rng.uniform(0, 2 * np.pi), reach * rng.uniform(0, 1)
        shade = Image.new("L", skull.size)
        shade.paste(alpha, (int(np.cos(turn) * far), int(np.sin(turn) * far)))
        shade = shade.filter(ImageFilter.GaussianBlur(reach))
        dark = rng.uniform(0.15, 0.6)
        shade = shade.point(lambda v: int(v * dark))
        ground = Image.composite(Image.new("RGB", skull.size), ground, shade)
    return Image.composite(skull, ground, alpha)


def cutaway(size, rng):
    """Box of the part to look at. An end, any part that holds a third of the picture or more, or everything."""
    w, h = size
    way = rng.random()
    if way < 0.35:
        side = max(min(w, h), int(CLOSE * max(w, h)))
        first = rng.random() < 0.5
        if w >= h:
            return (0, 0, side, h) if first else (w - side, 0, w, h)
        return (0, 0, w, side) if first else (0, h - side, w, h)
    if way < 0.65:
        share = np.sqrt(rng.uniform(0.35, 1.0))
        a, b = max(int(w * share), 16), max(int(h * share), 16)
        x, y = int(rng.integers(0, w - a + 1)), int(rng.integers(0, h - b + 1))
        return x, y, x + a, y + b
    return 0, 0, w, h


def chipped(alpha, rng, most=0.45):
    """The outline of a skull that lost an end or a few smaller pieces, with an uneven line where it broke."""
    a = np.asarray(alpha)
    y, x = np.nonzero(a > 128)
    if len(x) < 100:
        return alpha
    h, w = a.shape
    grid = np.mgrid[0:h, 0:w].astype(np.float32)
    rough = Image.fromarray(rng.standard_normal((7, 7)).astype(np.float32))
    rough = np.asarray(rough.resize((w, h), Image.Resampling.BICUBIC))
    if rng.random() < 0.6:  # an end, from any side
        turn = rng.uniform(0, 2 * np.pi)
        reach = grid[1] * np.cos(turn) + grid[0] * np.sin(turn) + rough * 0.04 * max(h, w)
        gone = reach > np.quantile(reach[y, x], 1 - rng.uniform(0.1, most))
    else:
        gone = np.zeros((h, w), bool)
        for _ in range(int(rng.integers(1, 4))):
            at = int(rng.integers(len(x)))
            wide, high = rng.uniform(0.06, 0.18, 2) * max(h, w)
            far = ((grid[1] - x[at]) / wide) ** 2 + ((grid[0] - y[at]) / high) ** 2
            gone |= far + 0.4 * rough < 1
    return Image.fromarray(np.where(gone, 0, a).astype(np.uint8))


def swapped(im, alpha, rng, size, ground=None, wanted=None, pull=(0.0, 0.6), broken=0.0):
    """One view of a skull on another ground, or on an even one when ground is None. Its own ground is gone.

    wanted is the tint of the skull that lay on the ground, and pull says how far the new one moves towards it.
    broken is how often the skull loses a part, as many skulls of finders have.
    """
    alpha = alpha if alpha.size == im.size else alpha.resize(im.size, Image.Resampling.BILINEAR)
    own = tint(im, alpha) if wanted else None
    layer = im.copy()
    layer.putalpha(alpha)
    layer.thumbnail((int(size * 1.7),) * 2, Image.Resampling.BICUBIC)
    less = broken > 0 and rng.random() < broken
    if less:
        layer.putalpha(chipped(layer.getchannel("A"), rng))
    if rng.random() < 0.6:
        layer = layer.transform(
            layer.size, Image.Transform.PERSPECTIVE, warp(layer.size, rng, 0.07), Image.Resampling.BILINEAR
        )  # fmt: skip
    if rng.random() < 0.5:
        layer = ImageOps.mirror(layer)
    turn = 90 * int(rng.integers(4)) if rng.random() < 0.4 else 0
    turn += rng.uniform(-20, 20) if rng.random() < 0.5 else 0
    if turn:
        layer = layer.rotate(turn, Image.Resampling.BILINEAR, expand=True)
    # Cut last, so that a cut through bone lies at the edge of the picture as in a real close-up.
    # A broken skull stays whole, or hardly anything of it would be left.
    part = layer if less else layer.crop(cutaway(layer.size, rng))
    layer = part if ImageStat.Stat(part.getchannel("A")).mean[0] > 255 * LEAST else layer
    if (
        rng.random() < 0.5
    ):  # the ground reaches the edges of the square, or black bars stay beside it
        field = Image.new("RGBA", (max(layer.size),) * 2)
        field.paste(layer, tuple((max(layer.size) - v) // 2 for v in layer.size))
        layer = field
    skull, alpha = layer.convert("RGB"), layer.getchannel("A")
    if own:
        skull = dyed(skull, own, wanted, rng.uniform(*pull))
    under = quiet(skull.size, rng) if ground is None else piece(ground, skull.size, rng)
    return laid(skull, alpha, under, rng)


def weathered(im, rng, much=0.4):
    """The light, colour and loss of detail that differ between cameras."""
    for change in (ImageEnhance.Brightness, ImageEnhance.Contrast, ImageEnhance.Color):
        im = change(im).enhance(rng.uniform(1 - much, 1 + much))
    if rng.random() < 0.15:
        im = ImageOps.grayscale(im).convert("RGB")
    if rng.random() < 0.25:
        small, big = max(int(max(im.size) * rng.uniform(0.3, 0.8)), 32), im.size
        im = im.copy()
        im.thumbnail((small, small), Image.Resampling.BILINEAR)
        im = im.resize(big, Image.Resampling.BILINEAR)
    if rng.random() < 0.15:
        held = io.BytesIO()
        im.save(held, "JPEG", quality=int(rng.integers(30, 80)))
        im = Image.open(io.BytesIO(held.getvalue())).convert("RGB")
    return im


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
