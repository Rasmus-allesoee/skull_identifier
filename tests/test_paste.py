"""Pasted museum skulls need their own ground each, and must stay inside the picture."""

import numpy as np
from PIL import Image

from skullbench.paste import chance, emptied, lifted, paste


def oval(size, box):
    ys, xs = np.mgrid[: size[1], : size[0]]
    x0, y0, x1, y1 = box
    return ((xs - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2 + (
        (ys - (y0 + y1) / 2) / ((y1 - y0) / 2)
    ) ** 2 < 1


def test_every_skull_draws_other_grounds():
    """In E018 all names ended in .jpg, so thousands of skulls shared four grounds."""
    draws = {
        tuple(chance(f"museum/{n:016x}.jpg", 18).integers(3000, size=4)) for n in range(200)
    }
    assert len(draws) == 200
    assert (
        chance("a.jpg", 1).integers(9, size=5) == chance("a.jpg", 1).integers(9, size=5)
    ).all()


def test_skull_lies_where_the_other_one_lay():
    rng = np.random.default_rng(0)
    ground = rng.integers(20, 90, (300, 400, 3)).astype(np.uint8)
    mask = oval((400, 300), (120, 90, 300, 200))
    ground[mask] = 200
    skull = Image.new("RGB", (220, 120), (180, 160, 120))
    alpha = Image.fromarray((oval((220, 120), (10, 10, 210, 110)) * 255).astype(np.uint8))
    out = paste(
        skull, alpha, Image.fromarray(ground), mask, np.random.default_rng(1), side=True
    )
    a = np.asarray(out, float).mean(2)
    k = out.width / 400
    assert out.size == (640, 480)
    assert a[int(145 * k), int(210 * k)] > 120  # bone in the middle
    assert a[int(20 * k), int(20 * k)] < 100  # ground in the corner


def test_no_ground_no_picture():
    full = np.ones((50, 60), bool)
    assert emptied(np.zeros((50, 60, 3), np.float32), full, np.random.default_rng(0)) is None


def test_only_a_clear_outline_is_lifted_from_a_find():
    im = Image.new("RGB", (200, 160), (90, 120, 60))
    skull = oval((200, 160), (40, 30, 160, 130))
    clear = lifted(im, lambda _: Image.fromarray((skull * 255).astype(np.uint8)))
    assert 0.9 < (np.asarray(clear) > 128).sum() / skull.sum() < 1
    vague = np.where(skull, 150, 60).astype(np.uint8)
    assert lifted(im, lambda _: Image.fromarray(vague)) is None
    two = skull | oval((200, 160), (165, 40, 198, 120))
    assert lifted(im, lambda _: Image.fromarray((two * 255).astype(np.uint8))) is None
