"""Several views of one skull, on synthetic vectors."""

from types import SimpleNamespace

import numpy as np
import pytest

from skullbench import sides
from skullid.whiten import unit


def world(seed=0, each=6, size=12):
    """Three species from three sides. A side moves every skull the same way."""
    rng = np.random.default_rng(seed)
    names = ["a a", "b b", "c c"]
    core = dict(zip(names, 3 * np.eye(size)[:3], strict=True))
    turn = {s: 4 * np.eye(size)[3 + i] for i, s in enumerate(sides.SIDES)}
    rows, x = [], []
    for k in names:
        for s in sides.SIDES:
            for i in range(each):
                rows.append((k, s, "naturalis" if s == "below" and i < 2 else "finds"))
                x.append(core[k] + turn[s] + rng.normal(0, 0.3, size))
    order = sorted(range(len(rows)), key=lambda i: rows[i][2] != "naturalis")
    rows, x = [rows[i] for i in order], unit(np.array(x)[order])
    bench = sum(r[2] == "naturalis" for r in rows)
    views = unit(x[:bench, None] + rng.normal(0, 0.02, (bench, 4, size)))
    return SimpleNamespace(
        x=x,
        labels=np.array([r[0] for r in rows]),
        sides=np.array([r[1] for r in rows]),
        worlds=np.array([r[2] for r in rows]),
        views=views,
        rendered=np.arange(bench),
        strangers=[],
        stranger_x=np.zeros((0, size)),
        names=np.array(names),
    )


@pytest.mark.parametrize("by", ["side", "species"])
@pytest.mark.parametrize("amount", [None, 0.001])
def test_one_model_names_every_side(by, amount):
    data, fresh = world(0), world(1)
    fitted = sides.fit(data, np.ones(len(data.x), bool), by, amount=amount)
    found = sides.by_species(fitted, sides.scores(fitted, fresh.x), data.names)
    assert (data.names[found.argmax(1)] == fresh.labels).mean() > 0.95


def test_the_side_is_guessed_and_can_be_stated():
    data, fresh = world(0), world(1)
    fitted = sides.fit(data, np.ones(len(data.x), bool))
    found = sides.scores(fitted, fresh.x)
    assert (sides.by_side(fitted, found) == fresh.sides).mean() > 0.95
    told = sides.by_species(fitted, found, data.names, "above")
    # A stated side keeps one direction per species, so nothing is added up.
    at = [i for i, (_, s) in enumerate(fitted["keys"]) if s == "above"]
    assert np.allclose(told, found[:, at])


def test_a_missing_side_is_borrowed_from_species_that_have_it():
    data = world(0)
    keep = ~((data.labels == "c c") & (data.sides == "side"))
    fitted = sides.fit(data, keep)
    assert ("c c", "side") in fitted["keys"]
    # The borrowed direction still names the side it never saw.
    fresh = world(1)
    unseen = (fresh.labels == "c c") & (fresh.sides == "side")
    found = sides.by_species(fitted, sides.scores(fitted, fresh.x[unseen]), data.names)
    assert (data.names[found.argmax(1)] == "c c").all()


def test_shares_of_one_group_add_up():
    found = np.array([[0.1, 0.2, 0.05]])
    both = sides.lump(found, [[0, 1], [2], []], sharp=10)
    assert np.isclose(np.exp(10 * both[0, 0]), np.exp(1) + np.exp(2))
    assert np.isclose(np.exp(10 * both[0, :2]).sum(), np.exp(10 * found).sum())
    assert both[0, 2] == -9


def test_photographs_of_one_skull_share_a_fold():
    a = dict(kind="collection", source="BBM", catalog="M1", key="16-m0001a", label="x")
    assert sides.fold(a) == sides.fold(a | dict(key="16-m0001b"))
    f = dict(kind="field", catalog="observer 1", record="123456789", label="x", key="k")
    assert sides.fold(f) == sides.fold(f | dict(record="2", label="y"))
    assert sides.skull(f) == "x:456789"
