"""E003 pixel statistics for triage of E002 warm crop proposals."""

from PIL import Image, ImageFilter


def features(im):
    native = im.width
    im = im.convert("RGB")
    im.thumbnail((300, 240))
    w, h = im.size
    rgb = im.get_flattened_data()
    mask = Image.new("L", im.size)
    mask.putdata([255 if r > 55 and r >= b - 5 and g > 35 else 0 for r, g, b in rgb])

    def fraction(box):
        region = mask.crop(box)
        return region.histogram()[255] / (region.width * region.height)

    middle = fraction((w // 3, h // 3, 2 * w // 3, 2 * h // 3))
    fill = fraction((0, 0, w, h))
    gray = im.convert("L")
    mask = gray.point(lambda x: 255 if x > 155 else 0)
    corners = max(
        fraction((x, y, x + w // 8, y + h // 8))
        for x in (0, w - w // 8)
        for y in (0, h - h // 8)
    )
    smooth = gray.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    dark = Image.new("L", im.size)
    dark.putdata(
        [
            255 if v < 110 and s - v >= 64 else 0
            for v, s in zip(gray.get_flattened_data(), smooth.get_flattened_data(), strict=True)
        ]
    )
    # Peak local density of high-contrast dark strokes.
    peak = max(dark.filter(ImageFilter.BoxBlur(8)).get_flattened_data()) / 255
    return native, round(fill, 3), round(middle, 3), round(corners, 3), round(peak, 3)


def flags(values):
    if values is None:
        return ["missing"]
    width, fill, middle, corner, peak = values
    checks = {
        "small": width < 180,
        "sparse": fill < 0.32,
        "solid": fill > 0.65,
        "hollow": middle < 0.60,
        "edge": corner > 0.40,
        "stroke": peak > 0.55,
    }
    return [k for k, v in checks.items() if v]


def accept(view, values):
    return view == "p" and not flags(values)
