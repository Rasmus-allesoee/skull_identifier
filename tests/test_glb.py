import io

import numpy as np
from PIL import Image

from skullbench import glb


def picture(size, kind="PNG", clear=False):
    rng = np.random.default_rng(1)
    im = Image.fromarray(rng.integers(0, 255, (size, size, 4 if clear else 3), np.uint8))
    held = io.BytesIO()
    im.save(held, kind)
    return held.getvalue()


def model(image):
    shape = np.arange(30, dtype="<f4").tobytes()
    after = np.arange(7, dtype="<u2").tobytes()
    packed, views = b"", []
    for piece in (shape, image, after):
        packed += b"\0" * (-len(packed) % 4)
        views.append(dict(buffer=0, byteOffset=len(packed), byteLength=len(piece)))
        packed += piece
    about = dict(
        asset=dict(version="2.0"),
        bufferViews=views,
        images=[dict(bufferView=1, mimeType="image/png")],
        buffers=[dict(byteLength=len(packed))],
    )
    return glb.closed(about, packed), shape, after


def piece(data, n):
    about, packed = glb.opened(data)
    v = about["bufferViews"][n]
    return packed[v["byteOffset"] : v["byteOffset"] + v["byteLength"]]


def test_only_the_picture_gets_smaller():
    data, shape, after = model(picture(600))
    small = glb.lighter(data, 128)
    assert len(small) < len(data) / 10
    assert piece(small, 0) == shape and piece(small, 2) == after
    assert Image.open(io.BytesIO(piece(small, 1))).size == (128, 128)
    assert glb.opened(small)[0]["images"][0]["mimeType"] == "image/jpeg"


def test_a_picture_with_holes_and_a_light_model_stay_as_they_are():
    data, *_ = model(picture(300, clear=True))
    assert glb.lighter(data, 64) == data
    held = io.BytesIO()
    Image.new("RGB", (64, 64), "white").save(held, "JPEG", quality=20)
    data, *_ = model(held.getvalue())
    assert glb.lighter(data, 128) == data


def ball(n):
    """A round shape whose triangles share no corners, turned and moved by its node."""
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, np.pi, n), indexing="ij")
    p = np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), 2 * np.cos(v)], -1)
    a, b, c, d = p[:-1, :-1], p[1:, :-1], p[:-1, 1:], p[1:, 1:]
    corners = np.stack([a, b, c, b, d, c], 2).reshape(-1, 3).astype("<f4")
    about = dict(
        asset=dict(version="2.0"),
        scenes=[dict(nodes=[0])],
        nodes=[dict(mesh=0, translation=[5, 0, 0], rotation=[0.5**0.5, 0, 0, 0.5**0.5])],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])],
        accessors=[dict(bufferView=0, componentType=5126, count=len(corners), type="VEC3")],
        bufferViews=[dict(buffer=0, byteLength=corners.nbytes)],
        buffers=[dict(byteLength=corners.nbytes)],
    )
    return glb.closed(about, corners.tobytes())


def test_a_bare_shape_is_joined_and_keeps_its_place_and_size():
    data = ball(80)
    made = glb.thinned(data, most=13_000)
    assert len(made) < len(data)
    corners, sides = glb.shape(*glb.opened(made))
    assert len(corners) < 80 * 80 and len(sides) <= 13_000
    # turned a quarter around x, its long axis lies along y
    assert np.allclose(np.ptp(corners, 0), [2, 4, 2], atol=0.02)
    assert np.allclose(corners.mean(0), [5, 0, 0], atol=0.02)
    normal = glb.numbers(*glb.opened(made), 1)
    assert np.allclose(np.linalg.norm(normal, axis=1), 1, atol=1e-3)


def test_a_shape_from_another_kind_of_file_becomes_a_model():
    """A block whose triangles each bring their own corners, as an STL file writes them."""
    at = np.array([[x, y, z] for x in (0, 3) for y in (0, 2) for z in (0, 1)], np.float32)
    sides = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
                      [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])  # fmt: skip
    corners, few = glb.joined(at[sides].reshape(-1, 3), np.arange(36).reshape(-1, 3))
    assert len(corners) == 8 and len(few) == 12
    again, back = glb.shape(*glb.opened(glb.bare(corners, few)))
    assert len(back) == 12 and np.allclose(sorted(map(tuple, again)), sorted(map(tuple, at)))
