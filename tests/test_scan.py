import os
import sys

import numpy as np
import pytest

from skullbench import scan


def test_directions_cover_the_sphere_and_differ_between_skulls():
    a, b = (scan.around(40, np.random.default_rng(s)) for s in (1, 2))
    assert np.allclose(np.linalg.norm(a, axis=1), 1)
    assert np.abs(a.mean(0)).max() < 0.05
    nearest = np.sort(a @ a.T, axis=1)[:, -2]
    assert np.degrees(np.arccos(nearest)).min() > 15
    assert np.abs(a - b).max() > 0.1


def test_the_camera_looks_at_the_skull_and_everything_is_in_the_picture():
    rng = np.random.default_rng(3)
    points = rng.normal(size=(500, 3)) * (0.5, 0.2, 0.1) + (0.1, 0, 0)
    points /= np.linalg.norm(points, axis=1).max()
    for towards in scan.around(30, rng):
        place, turned = scan.camera(towards, 3.0, rng.uniform(0, 6))
        assert np.allclose(turned.T @ turned, np.eye(3)) and np.isclose(
            np.linalg.det(turned), 1
        )
        assert np.allclose(-turned[:, 2], -place / 3)  # its own -z points at the middle
        lens, shift, size = scan.framed(points, place, turned, 640)
        assert size.max() == 640
        seen = (points - place) @ turned
        # in units of the longer side, as Blender counts the shift
        on = seen[:, :2] / -seen[:, 2:] * lens / 36 - shift
        half = size / 640 / 2
        assert (np.abs(on) <= half + 1e-3).all()
        assert (np.abs(on).max(0) > half * 0.9).all()


def test_light_never_burns_out_white_bone():
    rng = np.random.default_rng(5)
    for a in (scan.light(rng) for _ in range(200)):
        assert a["world"] + a["lamp"] / np.pi <= 1.06
        assert a["world"] > 0 and a["lamp"] > 0


def test_all_pictures_of_a_skull_together_tell_which_way_is_up():
    rng = np.random.default_rng(8)
    up = np.array([0.3, -0.8, 0.52])
    up /= np.linalg.norm(up)
    towards = scan.around(48, rng)
    high = towards @ up
    truth = np.where(high > scan.STEEP, 0, np.where(high < -scan.STEEP, 1, 2))
    chance = rng.dirichlet((1, 1, 1), 48) * 0.7  # a weak and noisy view of each on its own
    chance[np.arange(48), truth] += 0.3
    assert (chance.argmax(1) == truth).mean() < 0.9
    found, sides, sure = scan.upright(towards, chance)
    assert found @ up > np.cos(np.radians(20))
    assert np.mean([scan.SIDES[k] == s for k, s in zip(truth, sides, strict=True)]) > 0.85
    assert sure > 0.1


def test_pictures_made_before_time_runs_out_are_kept(tmp_path):
    slow = (
        "import pathlib, sys, time\nfrom skullbench import scan\nviews = []\n"
        "for n in range(int(sys.argv[2])):\n    views.append(dict(n=n))\n"
        "    scan.noted(pathlib.Path(sys.argv[1]), dict(views=views))\ntime.sleep(60)\n"
    )
    for made, folder in ((14, tmp_path / "enough"), (5, tmp_path / "few")):
        folder.mkdir()
        command = [sys.executable, "-c", slow, str(folder), str(made)]
        env = dict(os.environ, PYTHONPATH="src")
        if made == 14:
            assert len(scan.photographed(command, folder, 5, env=env)["views"]) == 14
        else:
            with pytest.raises(RuntimeError, match="5 pictures, stopped"):
                scan.photographed(command, folder, 5, env=env)
