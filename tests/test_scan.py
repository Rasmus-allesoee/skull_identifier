import numpy as np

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
