"""A skull on another ground keeps its shape and loses everything that lay around it."""

import csv

import numpy as np
from PIL import Image, ImageDraw

from skullbench import ground


def skull(size=(300, 200)):
    ys, xs = np.mgrid[: size[1], : size[0]]
    solid = ((xs - 150) / 110) ** 2 + ((ys - 100) / 70) ** 2 < 1
    a = np.zeros((size[1], size[0], 3), np.uint8)
    a[..., 1] = 255  # a green ground that must never be seen again
    a[solid] = (200, 180, 150)
    return Image.fromarray(a), Image.fromarray((solid * 255).astype(np.uint8))


def test_own_ground_is_gone_on_any_other():
    im, alpha = skull()
    other = Image.new("RGB", (240, 180), (90, 60, 40))
    for seed in range(40):
        rng = np.random.default_rng(seed)
        under = other if seed % 2 else None
        out = np.asarray(
            ground.swapped(im, alpha, rng, 224, under, [120.0, 110.0, 90.0, 30.0]), int
        )
        if seed % 2:
            assert not ((out[..., 1] > 200) & (out[..., 0] < 60)).any()
        assert out.shape[2] == 3 and max(out.shape) <= 400


def test_the_same_seed_gives_the_same_picture():
    im, alpha = skull()
    a, b = (np.asarray(ground.swapped(im, alpha, np.random.default_rng(3), 224)) for _ in "ab")
    assert (a == b).all()


def test_a_skull_alone_is_cut_close_and_square():
    im, alpha = skull()
    views = ground.views(im, alpha, (10, 20, 30))
    assert len(views) == 3 and all(v.width == v.height for v in views)
    whole = np.asarray(views[0], int)
    assert (whole[0, 0] == [10, 20, 30]).all()
    assert (np.abs(whole - [200, 180, 150]).max(2) < 5).mean() > 0.4


def test_only_a_clear_single_outline_is_believed():
    _, alpha = skull()
    good = ground.outline(alpha)
    assert ground.believed(good) and ground.usable(good)
    assert not ground.believed(good | dict(agree=0.85))  # three models saw different things
    assert ground.usable(good | dict(agree=0.85)) and not ground.usable(good | dict(agree=0.7))
    assert not ground.believed(ground.outline(alpha.point(lambda v: v // 2)))
    two = np.asarray(alpha).copy()
    two[:, 140:160] = 0
    assert not ground.believed(ground.outline(Image.fromarray(two)))
    assert not ground.believed(ground.outline(Image.new("L", (50, 50))))


def test_colour_moves_towards_the_skull_that_lay_there():
    im, alpha = skull()
    own = ground.tint(im, alpha)
    out = ground.dyed(im, own, [80.0, 90.0, 100.0, own[3]], 1.0)
    assert np.allclose(ground.tint(out, alpha)[:3], [80, 90, 100], atol=2)


def test_teachers_draw_grounds_only_with_a_believed_outline(tmp_path):
    from skullbench import tune

    im, alpha = skull()
    im.save(tmp_path / "a.jpg")
    alpha.save(tmp_path / "a.png")
    place = lambda n: (str(tmp_path / n), 0, (tmp_path / n).stat().st_size)  # noqa: E731
    where = {
        "x/a.jpg": place("a.jpg"),
        "outline/x_a.png": place("a.png"),
        "empty/x_a.jpg": place("a.jpg"),
    }
    good = dict(name="x/a.jpg", file="outline/x_a.png", **ground.outline(alpha))
    for n, rows in (
        ("outlines.csv", [good, good | dict(name="x/b.jpg", unsure=0.9)]),
        (
            "grounds.csv",
            [dict(name="x/a.jpg", file="empty/x_a.jpg", red=1, green=2, blue=3, spread=4)],
        ),
    ):
        with open(tmp_path / n, "w") as f:
            out = csv.DictWriter(f, list(rows[0]))
            out.writeheader()
            out.writerows(rows)
    some = tune.Grounds(tmp_path, where, dict(finds=[0.4, 0.3, 0.3], museum=[0, 0, 1]))
    assert set(some.alpha) == {"x/a.jpg"} and len(some.empty) == 1
    rng = np.random.default_rng(0)
    kept = [
        not some.view(im, dict(name="x/a.jpg", world="finds"), 64, rng)[1] for _ in range(300)
    ]
    assert 0.3 < np.mean(kept) < 0.5
    assert all(
        some.view(im, dict(name="x/a.jpg", world="museums"), 64, rng)[1] for _ in range(20)
    )
    assert not some.view(im, dict(name="x/b.jpg", world="finds"), 64, rng)[1]
    # One encoder can learn from grey pictures and coloured ones in turn
    both = tune.Grounds(tmp_path, where, dict(finds=[0, 1, 0], museum=[0, 0, 1]), grey=0.5)
    blue = Image.new("RGB", im.size, (40, 90, 200))
    seen = [
        np.asarray(both.view(blue, dict(name="x/a.jpg", world="finds"), 64, rng)[0], int)
        for _ in range(60)
    ]
    grey = np.mean([np.ptp(v, axis=-1).max() < 4 for v in seen])
    assert 0.3 < grey < 0.8


def test_a_photograph_with_an_outline_is_seen_alone(tmp_path):
    import io

    from skullbench import gpu
    from skullid.looks import Look

    im, alpha = skull()
    for n, x in (("a.jpg", im), ("a.png", alpha)):
        held = io.BytesIO()
        x.save(held, "JPEG" if n.endswith("jpg") else "PNG")
        (tmp_path / n).write_bytes(held.getvalue())
    place = lambda n: (str(tmp_path / n), 0, (tmp_path / n).stat().st_size)  # noqa: E731
    places = [(place("a.jpg"), place("a.png")), (place("a.jpg"), None), place("a.jpg")]
    alone, plain, bare = (gpu.Pictures(places, 64, Look(alone=True))[i] for i in range(3))
    assert alone.shape == plain.shape == (3, 64, 64, 3)
    assert (plain == bare).all()
    green = lambda a: ((a[..., 1] > 200) & (a[..., 0] < 60)).mean()  # noqa: E731
    assert green(plain) > 0.2 and green(alone) == 0


def test_a_broken_skull_loses_a_part_and_gains_none():
    _, alpha = skull()
    full = np.asarray(alpha) > 128
    lost = []
    for seed in range(60):
        left = np.asarray(ground.chipped(alpha, np.random.default_rng(seed))) > 128
        assert not (left & ~full).any()
        lost.append(1 - left.sum() / full.sum())
    assert min(lost) > 0 and max(lost) < 0.6 and 0.05 < np.mean(lost) < 0.35
    nothing = Image.new("L", (50, 50))
    assert ground.chipped(nothing, np.random.default_rng(0)) is nothing


def test_skulls_on_new_grounds_compete_whoever_photographed_them():
    from skullbench import tune

    # A polecat from a museum, a mink from a finder, and a mink that has no outline.
    targets, looks = np.array([0, 1, 1]), ["museum", "finds", "finds"]
    chance, moved = np.array([0.5, 0.3, 0.2]), np.array([0.8, 0.6, 0.0])
    at, share = tune.pooled(targets, looks, chance, 2, moved)
    kinds = sorted(set(looks))
    assert share.shape == (3, 2) and np.allclose(share.sum(1), 1)
    assert share[kinds.index("finds"), 0] == 0 and share[kinds.index("museum"), 1] == 0
    assert np.allclose(share[2], np.array([0.4, 0.18]) / 0.58)
    assert [kinds[i] for i in at] == looks


def test_yellow_and_grey_skulls_look_the_same_when_levelled():
    rng = np.random.default_rng(0)
    bone = rng.uniform(0.3, 1, (60, 80, 1))
    alpha = Image.new("L", (80, 60))
    alpha.paste(255, (10, 10, 70, 50))
    lamps = dict(museum=(200, 130, 50), find=(150, 150, 145))
    seen = {}
    for who, lamp in lamps.items():
        im = Image.fromarray((bone * lamp).astype(np.uint8))
        out = np.asarray(ground.levelled(im, alpha), float)
        assert (out[..., 0] == out[..., 2]).all()
        seen[who] = out[10:50, 10:70, 0]
    assert np.abs(seen["museum"] - seen["find"]).mean() < 4
    assert np.quantile(seen["find"], 0.5) > 60


def test_a_grey_look_uses_the_outline_for_tones_and_keeps_the_ground():
    from skullid.looks import Look

    im = Image.fromarray(np.full((60, 80, 3), (90, 60, 20), np.uint8))
    im.paste((220, 180, 120), (20, 20, 60, 40))
    im.paste((180, 140, 80), (20, 20, 40, 40))
    alpha = Image.new("L", im.size)
    alpha.paste(255, (20, 20, 60, 40))
    photo = Look(grey=True)(im, alpha)[0]
    assert (
        photo.size == im.size
        and photo.getpixel((50, 30))[0] > 230
        and photo.getpixel((2, 2))[0] < 10
    )
    alone = Look(alone=True, grey=True)(im, alpha)
    assert len(alone) == 3 and alone[0].getpixel((0, 0)) == (128, 128, 128)


def test_a_rendering_is_cut_out_of_its_flat_ground():
    ys, xs = np.mgrid[:200, :300]
    solid = ((xs - 150) / 110) ** 2 + ((ys - 100) / 70) ** 2 < 1
    arch = ((xs - 110) / 14) ** 2 + ((ys - 100) / 14) ** 2 < 1  # the ground shows through
    a = np.full((200, 300, 3), 48, np.float32)
    a[solid] = (200, 180, 150)
    a[90:94, 200:205] = 48  # a dark spot in the bone, too small to be ground
    a[arch] = 48
    a += np.random.default_rng(1).normal(0, 0.8, a.shape)
    alpha = np.asarray(ground.keyed(Image.fromarray(a.clip(0, 255).astype(np.uint8)))) > 128
    wanted = solid & ~arch
    assert (alpha == wanted).mean() > 0.99
    assert alpha[92, 202] and not alpha[100, 110] and not alpha[5, 5]
    assert ground.usable(ground.outline(Image.fromarray((alpha * 255).astype(np.uint8))))


def test_a_jaw_that_lies_apart_is_cut_away_and_a_whole_skull_is_left_alone():
    im = Image.new("RGBA", (200, 100), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.ellipse((10, 10, 110, 90), fill=(200, 190, 170, 255))
    assert ground.lone(im) == (im, 1.0)
    draw.rectangle((150, 40, 190, 60), fill=(200, 190, 170, 255))
    skull, share = ground.lone(im)
    assert 0.8 < share < 0.95 and skull.size[0] < 110
    assert np.asarray(skull)[..., 3].any(0).all()  # nothing clear is left at the sides


def test_only_a_skull_in_a_colour_that_bone_never_has_turns_grey():
    alpha = Image.new("L", (40, 30), 255)
    for colour, kept in (((180, 160, 130), True), ((120, 118, 121), True), ((40, 150, 70), False), ((90, 90, 170), False)):  # fmt: skip
        im = Image.new("RGB", (40, 30), colour)
        out = ground.bony(im, alpha)
        assert (out.getpixel((5, 5)) == colour) is kept
        assert kept or len(set(out.getpixel((5, 5)))) == 1
