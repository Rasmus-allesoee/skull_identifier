"""Check by eye that crops show the skull. Every source has to pass before it may teach.

Sorted photographs and automatic crops fail in ways that no score shows. In E017 the museum crops held the card with the
species name and hardly the skull, and nobody had looked. So a random sample of each source is drawn with its
box on the whole photograph, a person judges every one, and passed() decides.
"""

import math
import random

from PIL import Image, ImageDraw, ImageOps

FAULTS = dict(
    c="cut, part of the skull is outside",
    w="wide, the skull fills less than a third of the box",
    o="other thing in the box, such as a card, a hand or a second animal",
    n="no skull in the box",
)
BAD = "on"  # faults that teach something false. The others only waste pixels
LARGEST = 0.05  # share of bad crops that a source may have at most


def sample(rows, n=192, seed=17):
    """The same random rows every time, whatever order they came in."""
    rows = sorted(rows, key=lambda r: r["id"])
    return random.Random(seed).sample(rows, min(n, len(rows)))


def sheet(pictures, across=8, side=230):
    """Whole photographs with their box in red and their number, (image, box) each."""
    down = math.ceil(len(pictures) / across)
    page = Image.new("RGB", (across * side, down * side), "white")
    for n, (im, box) in enumerate(pictures):
        im = ImageOps.exif_transpose(im).convert("RGB")
        scale = (side - 6) / max(im.size)
        small = im.resize([max(int(v * scale), 1) for v in im.size])
        draw = ImageDraw.Draw(small)
        draw.rectangle([v * scale for v in box], outline="red", width=3)
        draw.rectangle([0, 0, 26, 13], fill="black")
        draw.text((3, 1), str(n), fill="yellow")
        page.paste(small, (n % across * side, n // across * side))
    return page


def upper(bad, n, z=1.64):
    """Highest share of bad crops that this sample still allows, by Wilson with 95% certainty."""
    p = bad / n
    middle = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (middle + spread) / (1 + z * z / n)


def passed(verdicts):
    """Verdicts are one text per crop, empty when it is fine. True when bad ones are rare enough."""
    bad = sum(any(f in BAD for f in v) for v in verdicts)
    return bool(verdicts) and bad / len(verdicts) <= LARGEST


def refuse(looked, sources):
    """Stop when a source that would teach has no passing sample. looked has rows of source, id and fault."""
    for source in sources:
        verdicts = [r["fault"] for r in looked if r["source"] == source]
        if not passed(verdicts):
            raise ValueError(f"The crops of {source} have not passed a check by eye")
