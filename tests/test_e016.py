"""Several views of one skull, on synthetic vectors, and the tables that E016 reports."""

import csv
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from skullbench import north, sides
from skullid import __main__ as command
from skullid import identify, layer, worlds
from skullid.evidence import OTHER, posterior
from skullid.species import SPECIES, TYPICAL, family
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


def test_finds_can_count_for_a_stated_share():
    assert np.allclose(sides.shares(["finds", "museums", "naturalis"]), 1 / 3)
    assert np.allclose(sides.shares(["finds", "museums", "naturalis"], 0.5), [0.5, 0.25, 0.25])
    assert np.allclose(sides.shares(["finds"], 0.5), 1)
    data = world(0)
    ready = sides.prepare(data, np.ones(len(data.x), bool))
    weight = sides.examples(ready, 0.5)
    mine = np.array([k == ("a a", "below") for k in ready["own"]])
    finds = weight[mine & (ready["spots"] == "finds")].sum()
    assert np.isclose(finds, weight[mine].sum() / 2) and np.isclose(weight.sum(), 1)


def test_the_pull_is_weaker_where_there_are_more_photographs():
    ready = dict(
        own=[("a", "side")] * 200 + [("b", "side")] * 10,
        keys=[("a", "side"), ("b", "side"), ("c", "side")],
    )
    assert np.allclose(sides.pull(ready, 0.0001), [0.00005, 0.001, 0.003])


def test_a_strong_pull_on_one_class_keeps_only_that_class_at_its_average():
    data = world(0)
    ready = sides.prepare(data, np.ones(len(data.x), bool))
    at = {k: i for i, k in enumerate(ready["keys"])}
    amount = np.full(len(at), 0.0001)
    amount[0] = 100.0
    target = np.array([at[k] for k in ready["own"]])
    weight = np.full(len(target), 1 / len(target))
    w, _ = layer.train(ready["z"], target, weight, ready["directions"], amount, rounds=2000)
    moved = np.linalg.norm(w - ready["directions"], axis=1)
    assert moved[0] < 0.01 * moved[1:].min()


def final(relatives=("a a", "b b")):
    data = world(0)
    ready = sides.prepare(data, np.ones(len(data.x), bool))
    return data, sides.adopted(ready, dict(finds=0.5, pull=0.001, split=0.0001), relatives)


def test_a_second_layer_divides_relatives_without_changing_their_sum():
    data, fitted = final()
    first = {k: v for k, v in fitted.items() if k != "within"}
    before, after = sides.scores(first, data.x), sides.scores(fitted, data.x)
    at = fitted["group"]
    assert not np.allclose(before[:, at], after[:, at])
    assert np.allclose(worlds.added(before[:, at], 16.0), worlds.added(after[:, at], 16.0))
    rest = np.setdiff1d(np.arange(before.shape[1]), at)
    assert np.allclose(before[:, rest], after[:, rest])


def shipped(tmp_path):
    data, fitted = final()
    names = dict(
        zip(
            ["a a", "b b", "c c"],
            ["Vulpes vulpes", "Canis familiaris", "Lutra lutra"],
            strict=True,
        )
    )
    arrays = sides.export(fitted)
    arrays["names"] = np.array([names[k] for k in arrays["names"]])
    known = dict(sharpness=24.0, agreement=0.25, threshold=-9.0)
    identify.save(tmp_path / "m.npz", arrays, **known)
    return data, fitted, names, identify.load(tmp_path / "m.npz")


def test_the_model_file_gives_the_development_scores(tmp_path):
    data, fitted, names, (stored, settings) = shipped(tmp_path)
    found = sides.by_species(fitted, sides.scores(fitted, data.x[::7]), data.names)
    for row, x in zip(found, data.x[::7], strict=True):
        named, _ = identify.by_name(stored, settings, x)
        assert np.allclose([named[names[k]] for k in data.names], row)


def test_two_photographs_are_joined_and_make_the_answer_more_certain(tmp_path):
    _, _, names, (stored, settings) = shipped(tmp_path)
    fresh = world(1)
    pick = lambda side: fresh.x[(fresh.labels == "c c") & (fresh.sides == side)][0]  # noqa: E731
    one = identify.answer(stored, settings, pick("above"))
    two = identify.answer(stored, settings, [pick("above"), pick("side")])
    assert one.sides == ("above",) and two.sides == ("above", "side")
    assert two.species[0][0] == names["c c"]
    apart = [identify.by_name(stored, settings, pick(s))[0] for s in ("above", "side")]
    mean = {k: (apart[0][k] + apart[1][k]) / 2 for k in apart[0]}
    assert dict(two.species) == pytest.approx(posterior(mean, 24.0 * 2**0.25))


def test_outside_species_are_summed_for_each_photograph_first():
    fitted = dict(centre=np.zeros(3), matrix=np.eye(3), directions=np.eye(3))
    fitted |= dict(names=np.array(["Lutra lutra", "Lontra canadensis", "Taxidea taxus"]))
    settings = dict(
        sharpness=8.0, threshold=-9.0, outside=["Lontra canadensis", "Taxidea taxus"]
    )
    photos = unit(np.array([[0.2, 1.0, 0.1], [0.2, 0.1, 1.0]]))
    named = [identify.by_name(fitted, settings, x)[0] for x in photos]
    assert named[0][OTHER] == pytest.approx(named[1][OTHER])
    found = identify.answer(fitted, settings, photos)
    assert not found.listed and found.other > 0.9


def test_new_names_do_not_change_the_earlier_list():
    assert len(SPECIES) == 33 and len(north.THIRTY) == 30
    assert set(TYPICAL) < set(SPECIES)
    assert family("Alces alces") == family("Cervus elaphus")
    assert family("Bos taurus") == family("Ovis aries") and family("Equus caballus") == "horses"


def test_the_command_takes_several_photographs_of_one_skull(tmp_path):
    paths = [tmp_path / n for n in ("below.jpg", "side.jpg", "model", "weights")]
    for p in paths:
        p.write_bytes(b"x")
    rest = ["--model", str(paths[2]), "--weights", str(paths[3])]
    args = command.arguments([str(paths[0]), str(paths[1]), *rest])
    assert args.photos == paths[:2]
    with pytest.raises(SystemExit):
        command.arguments([str(paths[0]), str(paths[1]), "--box", "1,2,3,4", *rest])


def table(name):
    with (Path("results/E016") / name).open() as f:
        return list(csv.DictReader(f))


def recall(rows, field):
    """Mean over species with five or more photographs."""
    groups = {}
    for r in rows:
        groups.setdefault(r["truth"], []).append(int(r[field]))
    return np.mean([np.mean(v) for v in groups.values() if len(v) >= 5])


def test_reported_confirmation_matches_its_table():
    rows = [r for r in table("confirmation.csv") if r["truth"] in north.THIRTY]
    reported = {
        "E015 shipped": ((80, 67), (67, 126), (55, 148)),
        "E016": ((81, 69), (74, 144), (61, 159)),
    }
    for arm, wanted in reported.items():
        for side, (species, hits) in zip(sides.SIDES, wanted, strict=True):
            mine = [r for r in rows if r["arm"] == arm and r["view"] == side]
            assert round(100 * recall(mine, "hit")) == species
            assert sum(int(r["hit"]) for r in mine) == hits
    assert len({r["key"] for r in rows}) == 533


def test_reported_strangers_and_joint_photographs_match_their_tables():
    mine = [r for r in table("confirmation.csv") if r["arm"] == "E016"]
    away = Counter((r["listed"], r["taught"]) for r in mine if r["named"] == "0")
    assert away["1", "0"] == 92 and away["0", "1"] == 72 and away["0", "0"] == 100
    joint = {r["views"]: r for r in table("joint.csv") if r["arm"] == "E016"}
    pair = joint["above + side"]
    assert [pair[k] for k in ("skulls", "alone_above", "alone_side", "together")] == [
        "88",
        "62",
        "56",
        "69",
    ]


def test_the_freeze_follows_its_written_rules():
    frozen = json.loads(Path("experiments/E016-views/frozen.json").read_text())
    arms = {(r["arm"], r["view"]): float(r["mean"]) for r in table("arms-bioclip2.bas.csv")}
    assert arms["sides_layer", "not needed"] == max(arms.values())
    cost = {r["added"]: float(r["mean"]) for r in table("subsets.csv")}
    joined = " + ".join(frozen["names_added"])
    assert cost["none"] - cost[joined] < 0.01
    assert cost["none"] - min(cost.values()) > 0.01  # goat on top of them


def test_the_owners_skulls_match_their_table():
    rows = [r for r in table("own.csv") if r["arm"] == "E016" and r["listed"] == "1"]
    count = Counter()
    for r in rows:
        count[r["views"], r["length"]] += int(r["hit"])
    assert count["below", "none"] == 7 and count["below", "exact"] == 12
    assert count["below + side", "none"] == 12 and count["below + side", "exact"] == 13


def test_every_kept_photograph_shows_one_view():
    review = Path("experiments/E016-views/review.csv")
    with review.open() as f:
        kept = [r for r in csv.DictReader(f) if r["status"] == "keep"]
    assert len(kept) == 3258 and {r["view"] for r in kept} == set(sides.SIDES)
    assert len({(r["label"], r["record"], r["photo"]) for r in kept}) == len(kept)
