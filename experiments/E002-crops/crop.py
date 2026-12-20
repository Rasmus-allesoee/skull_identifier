"""Image-only baseline. Propose a native-resolution cranium box or abstain."""

from PIL import Image, ImageFilter


def components(mask):
    """Four-connected regions of a binary mask, yielding half-open bounds and area."""
    w, h = mask.size
    stride = w + 2
    padded = Image.new("L", (stride, h + 2))
    padded.paste(mask, (1, 1))
    a = bytearray(padded.tobytes())
    for i, val in enumerate(a):
        if not val:
            continue
        queue = [i]
        a[i] = 0
        left, right, top, bottom = w, 0, h, 0
        for p in queue:
            y, x = divmod(p, stride)
            left, right = min(left, x - 1), max(right, x)
            top, bottom = min(top, y - 1), max(bottom, y)
            for n in (p - 1, p + 1, p - stride, p + stride):
                if a[n]:
                    a[n] = 0
                    queue.append(n)
        yield (left, top, right, bottom), len(queue)


def crop(im, refine=False):
    """Find a large non-rectangular object on dark or blue museum backgrounds."""
    small = im.convert("RGB")
    small.thumbnail((480, 480))
    w, h = small.size
    mask = Image.new("L", (w, h))
    mask.putdata(
        [
            255 if r > 55 and r >= b - 5 and g > 35 else 0
            for r, g, b in small.get_flattened_data()
        ]
    )
    warm = Image.new("L", (w, h))
    warm.putdata(
        [
            255 if r - b > 26 and g - b > 9 and r > 65 else 0
            for r, g, b in small.get_flattened_data()
        ]
    )
    if refine and mask.histogram()[255] > w * h * 0.68:
        mask = warm
    closed = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    candidates = []
    for box, area in components(closed):
        x, y, u, v = box
        width, height = u - x, v - y
        fill = area / (width * height)
        if (
            min(width, height) < 8
            or max(width, height) < 18
            or fill > 0.89
            or max(width / height, height / width) > 4
        ):
            continue
        if x == 0 or y == 0 or u == w or v == h:
            continue
        if refine:
            strength = warm.crop(box).histogram()[255] / (width * height)
            if strength < 0.035 or fill > 0.83:
                continue
            score = area * min(1.0, strength * 4) * (1 - fill) ** 0.5
        else:
            score = area
        candidates.append((score, box))
    if not candidates:
        return None
    _, (x, y, u, v) = max(candidates)
    pad = max(3, round(0.06 * max(u - x, v - y)))
    return (
        max(0, int((x - pad) * im.width / w)),
        max(0, int((y - pad) * im.height / h)),
        min(im.width, int((u + pad) * im.width / w)),
        min(im.height, int((v + pad) * im.height / h)),
    )
