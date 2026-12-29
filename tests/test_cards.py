"""Museum tables hold cards with the species name. In E017 those reached an encoder, so this must not come back."""

import numpy as np
import pytest
from PIL import Image, ImageDraw

from skullbench import cards, look


def table(grid=False):
    """A small skull, a jaw, two large cards with writing and rulers along two edges."""
    ground = (70, 95, 130) if grid else (12, 12, 12)
    im = Image.new("RGB", (1280, 1500), ground)
    draw = ImageDraw.Draw(im)
    if grid:
        for v in range(0, 1500, 60):
            draw.line([v, 0, v, 1500], fill=(150, 170, 200), width=3)
            draw.line([0, v, 1280, v], fill=(150, 170, 200), width=3)
    else:
        draw.rectangle([0, 0, 1280, 30], fill="white")
        draw.rectangle([0, 0, 30, 1500], fill="white")
    for box in ([600, 100, 1200, 450], [200, 700, 1200, 1400]):
        draw.rectangle(box, fill=(245, 243, 235))
        for y in range(box[1] + 40, box[3] - 40, 60):
            draw.line([box[0] + 40, y, box[2] - 40, y], fill=(20, 20, 20), width=6)
    draw.ellipse([150, 150, 450, 330], fill=(205, 170, 110))
    draw.polygon([(150, 480), (440, 470), (430, 540)], fill=(200, 165, 105))
    return im


@pytest.mark.parametrize("grid", [False, True])
def test_the_skull_is_cut_out_without_the_cards(grid):
    found = list(cards.pieces(table(grid)))
    middles = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for _, b in found]
    skull = [i for i, (x, y) in enumerate(middles) if abs(x - 300) < 25 and abs(y - 240) < 25]
    assert len(skull) == 1
    for crop, box in found:
        assert box[2] - box[0] < 420, "a card was kept"
        assert (np.asarray(crop).min(2) > 200).mean() < 0.02, "white paper in the crop"


def test_a_card_that_reaches_into_the_crop_is_painted_over():
    im = table()
    ImageDraw.Draw(im).rectangle([420, 90, 580, 142], fill="white")
    crop = min(cards.pieces(im), key=lambda p: abs(p[1][1] - 140))[0]
    assert (np.asarray(crop).min(2) > 200).mean() < 0.01


def test_an_unsure_picker_leaves_the_photograph_out():
    picker = dict(w=np.zeros(3), b=np.float32(-1))
    assert cards.cranium(table(), lambda im: [1, 0, 0], picker) is None


def test_a_source_passes_only_when_wrong_crops_are_rare():
    assert look.passed([""] * 95 + ["o"] * 5)
    assert look.passed([""] * 60 + ["c"] * 40), (
        "a cut skull wastes pixels and teaches nothing false"
    )
    assert not look.passed([""] * 94 + ["o"] * 5 + ["n"])
    assert not look.passed([])


def test_a_source_that_nobody_looked_at_cannot_teach():
    looked = [dict(source="finds", id=str(i), fault="") for i in range(20)]
    look.refuse(looked, ["finds"])
    with pytest.raises(ValueError, match="museum"):
        look.refuse(looked, ["finds", "museum"])


def test_vancouver_skull_is_found_between_card_and_ruler():
    im = Image.new("RGB", (800, 560), (20, 90, 80))
    draw = ImageDraw.Draw(im)
    draw.rectangle((10, 120, 300, 540), fill=(30, 30, 32))
    draw.rectangle((330, 10, 700, 100), fill=(230, 215, 170))
    draw.ellipse((360, 160, 480, 400), fill=(220, 200, 150))
    draw.line((560, 200, 600, 380), fill=(220, 200, 150), width=14)
    draw.rectangle((320, 480, 780, 550), fill=(20, 20, 20))
    x0, y0, x1, y1 = cards.on_green(im)
    assert 340 < x0 < 362 and 478 < x1 < 500 and 140 < y0 < 162 and 398 < y1 < 420
    assert cards.on_green(Image.new("RGB", (800, 560), (20, 90, 80))) is None


def test_black_cloth_shows_the_skull_and_hides_the_scale():
    im = Image.new("RGB", (1800, 1100), (4, 4, 4))
    draw = ImageDraw.Draw(im)
    draw.ellipse([120, 260, 1700, 900], fill=(190, 150, 110))
    draw.ellipse([700, 330, 900, 450], fill=(4, 4, 4))  # an opening in the skull
    draw.rectangle([0, 0, 700, 60], fill=(140, 140, 140))  # a grey card along the edge
    draw.line([120, 960, 420, 960], fill="white", width=5)  # a thin scale bar
    crop, box = cards.on_black(im)
    assert abs(box[0] - 57) < 12 and abs(box[2] - 1763) < 12 and abs(box[1] - 197) < 12
    a = np.asarray(crop).astype(int)
    pale = (a.min(2) > 100) & (np.ptp(a, axis=2) < 20)
    assert pale.mean() < 0.0005  # neither the card nor the bar is left
    assert (np.ptp(a, axis=2) > 40).mean() > 0.4


def test_other_grounds_are_left_to_other_croppers():
    im = Image.new("RGB", (900, 600), (225, 225, 220))
    ImageDraw.Draw(im).ellipse([200, 150, 700, 450], fill=(190, 150, 110))
    assert cards.on_black(im) is None
