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


def test_the_identifier_looks_at_the_photograph_and_at_the_skull_alone():
    from PIL import Image

    from skullid.identify import Identifier
    from skullid.looks import Look

    im = Image.fromarray(np.full((60, 100, 3), (60, 90, 40), np.uint8))
    im.paste((230, 200, 140), (20, 15, 80, 45))
    im.paste((160, 130, 80), (30, 20, 40, 30))
    alpha = Image.new("L", im.size)
    alpha.paste(255, (20, 15, 80, 45))
    encode = lambda x: np.asarray(x.convert("RGB").resize((4, 4)), float).ravel() + 1  # noqa: E731
    unit = lambda x: x / np.linalg.norm(x)  # noqa: E731

    def seen(ways, cutter):
        some = Identifier.__new__(Identifier)
        some.settings, some.encode, some.cutter = (
            dict(ways=ways, grey=True, cutter="x"),
            encode,
            cutter,
        )
        return some.vector(im)

    def one(look):
        whole, *ends = (unit(encode(x)) for x in look)
        return unit(whole + 0.5 * sum(ends))

    photo, alone = one(Look(grey=True)(im, alpha)), one(Look(True, True)(im, alpha))
    assert np.allclose(seen(("photo", "alone"), lambda x: alpha), unit(photo + alone))
    # Without an outline worth trusting the photograph is all there is.
    nothing = Image.new("L", im.size)
    assert np.allclose(seen(("photo", "alone"), lambda x: nothing), one(Look(grey=True)(im)))


def test_a_ruler_is_only_asked_for_when_it_can_decide():
    from skullid.evidence import telling

    logs = {k: float(np.log(v)) for k, v in dict(hare=98, rabbit=80, cat=92, weasel=36).items()}
    model = dict(centres=logs, spread=0.05)
    assert [k for k, _ in telling(model, [("hare", 0.5), ("rabbit", 0.4)])] == [
        "hare",
        "rabbit",
    ]
    assert telling(model, [("hare", 0.5), ("cat", 0.4)]) is None  # too close in size
    assert telling(model, [("hare", 0.95), ("rabbit", 0.05)]) is None  # already sure
    assert telling(model, [("hare", 0.4), ("cat", 0.3), ("weasel", 0.2)])[1][0] == "weasel"
    assert telling(model, [("bat", 0.5), ("hare", 0.4)]) is None  # no length known
