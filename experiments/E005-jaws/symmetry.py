"""Palatal proposal check for horizontally posed Naturalis skulls."""

from PIL import Image, ImageChops, ImageOps


def symmetry(image):
    small = image.convert("RGB").resize((128, 96))
    mask = Image.new("L", small.size)
    mask.putdata(
        [
            255 if r > 55 and r >= b - 5 and g > 35 else 0
            for r, g, b in small.get_flattened_data()
        ]
    )
    count = mask.histogram()[255]
    if not count:
        return 0.0
    flipped = ImageOps.flip(mask)
    overlap = 0
    for shift in range(-24, 25):
        shifted = flipped.crop((0, shift, 128, 96 + shift))
        common = ImageChops.darker(mask, shifted)
        score = common.histogram()[255]
        if score >= overlap:
            overlap = score
            best = common
    return round(
        min(
            best.crop(box).histogram()[255] / max(1, mask.crop(box).histogram()[255])
            for box in [(0, 0, 32, 96), (96, 0, 128, 96)]
        ),
        3,
    )


def screen(baseline, score):
    return baseline and score >= 0.55
