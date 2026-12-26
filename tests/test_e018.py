"""The parts of the trainings of E018 that do not depend on a machine."""

import numpy as np
import pytest


def test_the_learning_rate_rises_and_falls():
    from skullbench.tune import pace

    found = [pace(s, 100, 5) for s in range(100)]
    assert found[0] == pytest.approx(0.2)
    assert max(found) == pytest.approx(max(found[4:6]))
    assert found[-1] < 0.001 and all(a >= b for a, b in zip(found[5:], found[6:], strict=False))


def test_the_outline_model_sees_the_shape_of_the_picture():
    from skullid.outline import LONG, shape

    assert shape((672, 330), True) == (LONG, LONG)
    w, h = shape((672, 330), False)
    assert (w, h) == (1024, 512) and w % 32 == h % 32 == 0
    assert min(shape((2000, 10), False)) == 32


def test_a_training_is_prepared_the_same_way_on_every_machine(tmp_path):
    from PIL import Image

    from skullbench import tune

    images = tmp_path / "a"
    images.mkdir()
    rows = []
    for i, (label, world) in enumerate(
        [("Neogale vison", "finds"), ("Mustela erminea", "naturalis")] * 2
    ):
        Image.fromarray(np.full((40, 60, 3), 40 * i, np.uint8)).save(images / f"{i}.jpg")
        rows.append(dict(name=f"a/{i}.jpg", label=label, genus=label.split()[0], family="Mustelidae", view="side", world=world, who=str(i), trust="1", role="teach"))  # fmt: skip
    table = tmp_path / "teach.csv"
    keys = list(rows[0])
    table.write_text("\n".join([",".join(keys), *(",".join(r[k] for k in keys) for r in rows)]))
    settings = dict(
        table=str(table),
        images=str(tmp_path),
        power=0.5,
        finds=0.5,
        listed=1.0,
        prior=1,
        size=32,
    )
    ready = tune.prepare(settings, lambda *a: None)
    assert ready.names[0] == ["Mustela erminea", "Neogale vison"]
    # Finds hold only mink and the museum only stoats, so neither competes with the other.
    assert ready.shares[0].tolist() == [[0, 1], [1, 0]]
    picture, about = tune.drawn(ready, settings, 1)[0]
    assert picture.shape == (32, 32, 3) and len(about) == 4
