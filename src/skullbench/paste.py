"""Put a museum skull into a photograph by a finder, in place of the skull that lay there. Needs scipy.

Species that only museums photographed are learned together with cloth, grid paper and studio light. A pasted
picture keeps the anatomy of the museum skull and takes ground, light, colour and sharpness from a find. The find
gives its place, never its name, so pick the two at random or a ground will stand for a species.
"""

import io
import zlib

import numpy as np
from PIL import Image, ImageFilter

LONG = 640  # pixels on the long side of the finished picture
LEAST = 0.06  # share of the picture that a mask must cover to be believed


def chance(name, seed=0):
    """Random numbers of its own for every skull. The end of a file name is the same for all of them."""
    return np.random.default_rng([seed, zlib.crc32(name.encode())])


def largest(mask):
    """The biggest connected thing in a mask, without holes that light shines through by mistake."""
    from scipy import ndimage as nd

    marks, count = nd.label(mask)
    if not count:
        return mask
    size = np.bincount(marks.ravel())
    size[0] = 0
    return marks == size.argmax()


def flat_ground(a):
    """Colour of an even ground, from the rim of a museum crop."""
    rim = np.concatenate(
        [
            a[:6].reshape(-1, 3),
            a[-6:].reshape(-1, 3),
            a[:, :6].reshape(-1, 3),
            a[:, -6:].reshape(-1, 3),
        ]
    )
    return np.median(rim, 0)


def cutout(im, masker):
    """Soft mask of a museum skull. What stands out for the network and also differs from the cloth."""
    from scipy import ndimage as nd

    soft = np.asarray(masker(im), np.float32) / 255
    a = np.asarray(im, np.float32)
    apart = np.abs(a - flat_ground(a)).max(2)
    solid = nd.binary_opening((soft > 0.35) & (apart > 22), np.ones((3, 3)))
    solid = largest(nd.binary_closing(solid, np.ones((5, 5))))
    # Arches and eye sockets stay open when the cloth shows through them, small specks do not.
    holes = nd.binary_fill_holes(solid) & ~solid
    marks, count = nd.label(holes)
    if count:
        size = np.bincount(marks.ravel())
        small = np.isin(marks, np.flatnonzero(size < 0.002 * solid.size))
        solid |= small & (marks > 0)
    edge = nd.binary_erosion(solid, np.ones((3, 3)))
    return Image.fromarray(
        (nd.gaussian_filter(edge.astype(np.float32), 0.9) * 255).astype(np.uint8)
    )


def lifted(im, masker):
    """Soft mask of a skull on a find's own busy ground, or None when the network is unsure of its outline.

    If only museum skulls are pasted, a pasted look stands for the few species that museums have. Skulls by finders are
    pasted as well, so that every species has pictures of that kind.
    """
    from scipy import ndimage as nd

    soft = np.asarray(masker(im), np.float32) / 255
    every = soft > 0.5
    solid = largest(every)
    if solid.sum() < 0.9 * every.sum() or not 0.12 < solid.mean() < 0.75:
        return None
    if ((soft > 0.15) & (soft < 0.85)).sum() > 0.35 * (soft >= 0.85).sum():
        return None
    edge = nd.binary_erosion(
        solid, np.ones((3, 3)), iterations=max(int(0.004 * max(solid.shape)), 1)
    )
    return Image.fromarray(
        (nd.gaussian_filter(edge.astype(np.float32), 0.9) * 255).astype(np.uint8)
    )


def seat(im, masker):
    """Mask of the skull in a find, or None when it is not clear or other bones lie beside it."""
    every = np.asarray(masker(im)) > 110
    mask = largest(every)
    alone = mask.sum() > 0.85 * every.sum()
    return mask if alone and LEAST < mask.mean() < 0.75 else None


def axis(mask):
    """Centre, half length and direction of the long axis of a mask."""
    ys, xs = np.nonzero(mask)
    p = np.stack([xs, ys], 1).astype(np.float32)
    middle = p.mean(0)
    _, axes = np.linalg.eigh(np.cov((p - middle).T))
    long = axes[:, 1]
    along = (p - middle) @ long
    low, high = np.percentile(along, [0.5, 99.5])
    return (
        middle + long * (low + high) / 2,
        (high - low) / 2,
        float(np.degrees(np.arctan2(long[1], long[0]))),
    )


def emptied(a, mask, rng):
    """The ground of a find with its skull covered by other parts of the same ground."""
    from scipy import ndimage as nd

    a, hole = a.copy(), nd.binary_dilation(mask, iterations=max(int(0.02 * max(mask.shape)), 3))
    h, w = hole.shape
    clear = ~hole
    if clear.mean() < 0.08:
        return None
    for _ in range(60):
        if not hole.any():
            break
        (
            source,
            open_,
        ) = a, clear
        if rng.random() < 0.5:
            source, open_ = source[:, ::-1], open_[:, ::-1]
        if rng.random() < 0.5:
            source, open_ = source[::-1], open_[::-1]
        dy, dx = int(rng.integers(h)), int(rng.integers(w))
        source, open_ = np.roll(source, (dy, dx), (0, 1)), np.roll(open_, (dy, dx), (0, 1))
        fill = hole & open_
        if fill.sum() < 0.12 * hole.sum() and _ < 45:
            continue
        a[fill] = source[fill]
        hole = hole & ~fill
    if hole.any():
        a[hole] = np.median(a[clear], 0)
    # Seams between patches are softened, the ground around stays as it was.
    ring = nd.binary_dilation(mask, iterations=max(int(0.02 * max(mask.shape)), 3))
    soft = nd.gaussian_filter(ring.astype(np.float32), 2)[..., None]
    return a * (1 - 0.6 * soft) + nd.gaussian_filter(a, (1.2, 1.2, 0)) * 0.6 * soft


def warp(size, rng, amount):
    """Coefficients of a mild change of perspective, as PIL wants them."""
    w, h = size
    there = np.array([[0, 0], [w, 0], [w, h], [0, h]], float)
    here = there + rng.uniform(-amount, amount, (4, 2)) * [w, h]
    rows = []
    for (x, y), (u, v) in zip(here, there, strict=True):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(rows), there.reshape(-1)).tolist()


def sharpness(grey, mask):
    """How much fine detail a skull shows, compared with its contrast."""
    from scipy import ndimage as nd

    inner = nd.binary_erosion(mask, iterations=3)
    if inner.sum() < 200:
        return None
    fine = grey - nd.gaussian_filter(grey, 1.0)
    return float(fine[inner].std() / max(grey[inner].std(), 1e-3))


def slowly(values, sigma):
    """A wide blur, worked out at an eighth of the size because it holds no detail."""
    from scipy import ndimage as nd

    im = Image.fromarray(np.asarray(values, np.float32))
    small = im.resize([max(v // 8, 4) for v in im.size], Image.Resampling.BOX)
    small = Image.fromarray(nd.gaussian_filter(np.asarray(small), sigma / 8))
    return np.asarray(small.resize(im.size, Image.Resampling.BICUBIC))


def paste(skull, alpha, find, mask, rng, side=False, moved=0.10, outline=False):
    """One new picture, or None when the find has no ground to spare.

    skull and alpha come from a museum, find and mask from a finder. Side views keep the teeth down. outline adds the exact
    mask of the skull in the new picture, to measure how well a model finds it.
    """
    from scipy import ndimage as nd

    ratio = LONG / max(find.size)
    size = tuple(max(int(v * ratio), 32) for v in find.size)
    find = find.resize(
        size, Image.Resampling.LANCZOS if ratio < 1 else Image.Resampling.BICUBIC
    )
    mask = np.asarray(Image.fromarray(mask).resize(size, Image.Resampling.NEAREST))
    a = np.asarray(find, np.float32)
    ground = emptied(a, mask, rng)
    if ground is None:
        return None
    centre, half, turn = axis(mask)
    _, mine, own = axis(np.asarray(alpha) > 128)
    grow = half / mine * rng.uniform(0.95, 1.2)
    layer = skull.convert("RGB").copy()
    layer.putalpha(alpha)
    layer = layer.resize([max(int(v * grow), 8) for v in layer.size], Image.Resampling.LANCZOS)
    layer = layer.transform(
        layer.size,
        Image.Transform.PERSPECTIVE,
        warp(layer.size, rng, moved),
        Image.Resampling.BICUBIC,
    )
    if rng.random() < 0.5:
        layer = layer.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        own = -own
    # The snout may point either way, as it does among finds.
    tilt = (own - turn + 90) % 180 - 90 + rng.normal(0, 6)
    layer = layer.rotate(
        tilt + (0 if side else 180 * int(rng.integers(2))),
        Image.Resampling.BICUBIC,
        expand=True,
    )
    x0, y0, x1, y1 = layer.getchannel("A").point(lambda v: 255 * (v > 128)).getbbox()
    fit = min(1.0, 0.98 * size[0] / (x1 - x0), 0.98 * size[1] / (y1 - y0))
    layer = layer.crop((x0, y0, x1, y1))
    layer = layer.resize([max(int(v * fit), 8) for v in layer.size], Image.Resampling.LANCZOS)
    # It lies where the other one lay, moved in from the edge when it would stick out.
    spot = [
        int(np.clip(c - s / 2, 0, w - s))
        for c, s, w in zip(centre, layer.size, size, strict=True)
    ]
    field = Image.new("RGBA", size)
    field.paste(layer, tuple(spot))
    b = np.asarray(field, np.float32)
    over, b = b[..., 3:] / 255, b[..., :3]
    solid = over[..., 0] > 0.5
    if solid.mean() < LEAST * 0.6:
        return None

    # Colour and contrast move towards those of the skull that lay there.
    there, mine = a[mask], b[solid]
    strength = rng.uniform(0.35, 1.0)
    level = there.mean(0) + (b - mine.mean(0)) * np.clip(
        there.std() / max(mine.std(), 1), 0.6, 1.6
    )
    b = b * (1 - strength) + level * strength
    # So does the slow change of light across it, shadows included.
    light = a.mean(2)
    slow = 0.09 * max(size)
    here = slowly(mask, slow)
    part = slowly(np.where(mask, light, 0), slow) / np.maximum(here, 0.05)
    part = np.where(here > 0.06, part, light[mask].mean())
    b *= np.clip(part / light[mask].mean(), 0.5, 1.5)[..., None] ** rng.uniform(0, 0.9)
    # A blurred find cannot carry a sharp skull.
    sharp, wanted = sharpness(b.mean(2), solid), sharpness(light, mask)
    if sharp and wanted and wanted < sharp:
        for blur in (0.5, 0.8, 1.1, 1.5, 2.0, 2.6):
            tried = nd.gaussian_filter(b, (blur, blur, 0))
            if (sharpness(tried.mean(2), solid) or 0) <= wanted:
                break
        b = tried
    # A soft shadow seats the skull on its ground.
    angle, far = rng.uniform(0, 2 * np.pi), rng.uniform(0.005, 0.03) * max(size)
    shade = nd.shift(over[..., 0], (np.sin(angle) * far, np.cos(angle) * far), order=1)
    shade = np.clip(slowly(shade, rng.uniform(0.012, 0.03) * max(size)), 0, 1)
    ground = ground * (1 - rng.uniform(0.2, 0.6) * shade[..., None])
    out = ground * (1 - over) + b * over
    out = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    held = io.BytesIO()
    out.filter(ImageFilter.GaussianBlur(0.3)).save(
        held, "JPEG", quality=int(rng.integers(70, 93))
    )
    out = Image.open(io.BytesIO(held.getvalue())).convert("RGB")
    return (out, Image.fromarray((over[..., 0] * 255).astype(np.uint8))) if outline else out


def cloth(size, rng):
    """An even ground as museums, tables and cut-out pictures have it. Black, white, grey or any quiet colour, with uneven light."""
    w, h = size
    way = rng.random()
    if way < 0.25:
        base = np.full(3, rng.uniform(0, 25))
    elif way < 0.5:
        base = np.full(3, rng.uniform(225, 255))
    elif way < 0.65:
        base = np.full(3, rng.uniform(60, 200))
    else:
        base = rng.uniform(20, 230) + rng.uniform(-45, 45, 3)
    ys, xs = np.mgrid[:h, :w].astype(np.float32)
    slope, turn = rng.uniform(0, 0.25), rng.uniform(0, 2 * np.pi)
    light = 1 + slope * ((xs / w - 0.5) * np.cos(turn) + (ys / h - 0.5) * np.sin(turn))
    grain = rng.normal(0, rng.uniform(0, 5), (h, w, 1))
    a = base[None, None] * light[..., None] + grain
    if rng.random() < 0.15:  # squares, as on cutting mats and grid paper
        step, line = int(rng.integers(24, 90)), rng.uniform(-50, 50)
        a[::step] += line
        a[:, ::step] += line
    return np.clip(a, 0, 255).astype(np.float32)


def plainly(skull, alpha, rng, side=False, moved=0.06):
    """The skull alone on an even ground, turned and lit a little differently. None when the mask holds nothing."""
    layer = skull.convert("RGB").copy()
    layer.putalpha(alpha)
    layer = layer.transform(
        layer.size,
        Image.Transform.PERSPECTIVE,
        warp(layer.size, rng, moved),
        Image.Resampling.BICUBIC,
    )
    if rng.random() < 0.5:
        layer = layer.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    layer = layer.rotate(
        rng.normal(0, 8) + (0 if side else 90 * int(rng.integers(4))),
        Image.Resampling.BICUBIC,
        expand=True,
    )
    box = layer.getchannel("A").point(lambda v: 255 * (v > 128)).getbbox()
    if box is None:
        return None
    layer = layer.crop(box)
    ratio = LONG / max(layer.size) * rng.uniform(0.75, 0.95)
    layer = layer.resize([max(int(v * ratio), 8) for v in layer.size], Image.Resampling.LANCZOS)
    size = tuple(int(v + LONG * rng.uniform(0.04, 0.2)) for v in layer.size)
    field = Image.new("RGBA", size)
    field.paste(
        layer,
        tuple(int(rng.integers(0, a - b + 1)) for a, b in zip(size, layer.size, strict=True)),
    )
    b = np.asarray(field, np.float32)
    over, b = (
        b[..., 3:] / 255,
        b[..., :3] * rng.uniform(0.85, 1.15) * rng.uniform(0.94, 1.06, 3),
    )
    shade = slowly(over[..., 0], rng.uniform(0.008, 0.03) * max(size)) * (rng.random() < 0.6)
    ground = cloth(size, rng) * (1 - rng.uniform(0.1, 0.5) * shade[..., None])
    out = np.clip(ground * (1 - over) + b * over, 0, 255).astype(np.uint8)
    return Image.fromarray(out)
