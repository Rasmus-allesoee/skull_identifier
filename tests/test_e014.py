"""Mixed worlds, the one-photograph command and the reported E014 tables."""

import csv
import json
from collections import Counter
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

from PIL import Image  # noqa: E402

from skullbench.north import THIRTY as SPECIES  # noqa: E402
from skullid import identify, worlds  # noqa: E402
from skullid.__main__ import arguments  # noqa: E402
from skullid.crop import closeups, propose  # noqa: E402
from skullid.evidence import length_terms  # noqa: E402
from skullid.species import TYPICAL, family  # noqa: E402
from skullid.whiten import unit  # noqa: E402

HERE = Path("experiments/E014-thirty")
RESULTS = Path("results/E014")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def toy(seed=0):
    """Three species. Museum photographs share one offset, finds another, c has only finds."""
    rng = np.random.default_rng(seed)
    kinds, offset = dict(a=0, b=1, c=2), dict(naturalis=8, finds=9)
    rows = [(k, "naturalis") for k in "ab" for _ in range(4)]
    rows += [(k, "finds") for k in "abc" for _ in range(6)]
    x = 0.05 * rng.normal(size=(len(rows), 12))
    for i, (k, w) in enumerate(rows):
        x[i, kinds[k]] += 1
        x[i, offset[w]] += 1.5
    labels, where = (np.array(v) for v in zip(*rows, strict=True))
    views = np.repeat(x[:8, None], 3, 1) + 0.02 * rng.normal(size=(8, 3, 12))
    return unit(x), labels, where, np.arange(8), unit(views)


@pytest.mark.parametrize("mode", worlds.MODES)
def test_a_species_without_museum_skulls_does_not_swallow_the_finds(mode):
    x, labels, where, rendered, views = toy()
    fitted = worlds.fit(x, labels, where, rendered, views, 0.3, mode)
    fresh, truth, _, _, _ = toy(seed=1)
    named = fitted["names"][worlds.scores(fitted, fresh).argmax(1)]
    assert (named == truth).all()


def test_each_world_counts_once_however_many_skulls_it_has():
    z = np.array([[1.0, 0], [1, 0], [1, 0], [0, 1.0]])
    labels, where = np.array(["a"] * 4), np.array(["finds"] * 3 + ["naturalis"])
    names, direction = worlds.averages(z, labels, where)
    assert list(names) == ["a"] and np.allclose(direction, unit(np.array([[1.0, 1.0]])))
    with pytest.raises(ValueError):
        worlds.averages(z, labels, where, "other")


@pytest.fixture
def model(tmp_path):
    x, labels, where, rendered, views = toy()
    fitted = worlds.fit(x, labels, where, rendered, views, 0.3)
    listed = np.array(["Lepus europaeus", "Lutra lutra", "Meles meles"])
    path = tmp_path / "model.npz"
    identify.save(path, fitted | dict(names=listed), sharpness=16.0, threshold=0.5)
    return path


def test_a_saved_model_names_a_photograph_and_can_refuse(model):
    fitted, settings = identify.load(model)
    x, labels, *_ = toy(seed=2)
    found = identify.answer(fitted, settings, x[-1])
    assert labels[-1] == "c" and found.species[0][0] == "Meles meles"
    assert found.listed and found.families[0][0] == family("Meles meles")
    assert abs(sum(share for _, share in found.species) - 1) < 1e-9
    assert "badger (Meles meles)" in found.text()
    odd = identify.answer(fitted, settings | dict(threshold=0.9999), x[-1])
    assert not odd.listed and odd.text().startswith("No listed species fits well")


def test_length_is_ignored_unless_the_model_carries_lengths(model):
    fitted, settings = identify.load(model)
    x = toy()[0]
    plain = identify.answer(fitted, settings, x[-1])
    assert identify.answer(fitted, settings, x[-1], mm=130) == plain
    centres = {"Lepus europaeus": 4.6, "Lutra lutra": 4.7, "Meles meles": 4.9}
    sized = settings | dict(lengths=dict(centres=centres, spread=0.06))
    assert identify.answer(fitted, sized, x[-1], mm=130).used_length


def test_a_model_for_another_encoder_is_refused(model, monkeypatch):
    spec = identify.SPECS["dinov2-s"]
    monkeypatch.setitem(identify.SPECS, "bioclip2", spec)
    with pytest.raises(ValueError):
        identify.load(model)


def test_automatic_crop_follows_the_object_and_falls_back_to_the_whole_photo():
    im, mark = Image.new("RGB", (400, 200)), Image.new("L", (400, 200))
    mark.paste(255, (100, 50, 200, 150))
    x0, y0, x1, y1 = propose(im, lambda small: mark)
    assert 90 <= x0 < 101 and 199 <= x1 <= 210 and 40 <= y0 < 51 and 149 <= y1 <= 160
    assert propose(im, lambda small: Image.new("L", small.size)) == [0, 0, 400, 200]


def test_closeups_cover_both_ends_whichever_way_the_skull_lies():
    im = Image.new("RGB", (900, 300))
    im.paste("red", (0, 0, 90, 300))
    im.paste("blue", (810, 0, 900, 300))
    for turned in (im, im.rotate(90, expand=True)):
        ends = closeups(turned)
        assert [max(e.size) for e in ends] == [540, 540]
        colours = [{c for _, c in e.getcolors()} for e in ends]
        assert [(255, 0, 0) in c for c in colours].count(True) == 1
        assert [(0, 0, 255) in c for c in colours].count(True) == 1
    assert closeups(Image.new("RGB", (300, 300)))[0].size == (300, 300)


def test_blend_keeps_the_whole_skull_in_the_lead():
    whole, end = np.array([[1.0, 0, 0]]), np.array([[0, 5.0, 0]])
    mixed = worlds.blend(whole, [end, end])
    assert np.isclose(np.linalg.norm(mixed), 1) and np.isclose(mixed[0, 0], mixed[0, 1])
    assert worlds.blend(whole, [whole, end])[0, 0] > worlds.blend(whole, [end, end])[0, 0]


def test_command_refuses_bad_input(tmp_path, capsys):
    photo = tmp_path / "skull.png"
    Image.new("RGB", (10, 10)).save(photo)
    there = ["--model", str(photo), "--weights", str(photo)]
    assert arguments([str(photo), "--box", "1,2,3,4", *there]).box == [1, 2, 3, 4]
    for bad in ([str(photo), "--box", "1,2,3", *there], [str(tmp_path / "none.jpg"), *there]):
        with pytest.raises(SystemExit):
            arguments(bad)


def test_a_roughly_known_species_gets_its_own_spread():
    model = dict(centres=dict(a=4.0, b=4.0), spread=0.05, own=dict(b=0.3))
    terms = length_terms(model, 80)
    assert terms["b"] > terms["a"]


def test_thirty_species_with_families_and_typical_lengths():
    assert len(SPECIES) == 30 and set(TYPICAL) & set(SPECIES) < set(SPECIES)
    assert family("Mustela erminea") == family("Meles meles") != family("Vulpes vulpes")


def test_every_photograph_was_decided_and_no_species_is_missing_references():
    review = read(HERE / "review.csv")
    assert len({r["key"] for r in review}) == len(review) == 554
    assert all(r["note"] for r in review if r["status"] == "hold")
    kept = [r for r in review if r["status"] == "keep"]
    halves = Counter(r["half"] for r in kept)
    assert halves == dict(reference=236, confirmation=157, reserve=87, tuning=19, strangers=26)
    listed = {r["label"] for r in kept if r["half"] == "reference"}
    assert len(listed) == 22 and listed < set(SPECIES)
    away = {r["half"]: {x["label"] for x in kept if x["half"] == r["half"]} for r in kept}
    assert not away["tuning"] & away["strangers"]
    assert not (away["tuning"] | away["strangers"]) & set(SPECIES)
    assert all(len(json.loads(r["box"])) == 4 for r in kept)


def test_frozen_setting_follows_the_amended_rule():
    table = read(RESULTS / "mixtures.csv")
    frozen = json.loads((HERE / "frozen.json").read_text())
    base = table[0]
    assert (base["close"], base["mode"], base["limit"]) == ("False", "frozen", "all")
    fair = [r for r in table if float(r["family"]) >= float(base["family"])]
    best = max(fair, key=lambda r: float(r["species"]))
    assert (best["close"], best["mode"]) == (str(frozen["close"]), frozen["mode"])
    assert float(best["shrinkage"]) == frozen["shrinkage"] and best["limit"] == "all"


def test_reported_confirmation_matches_its_table():
    rows = [r for r in read(RESULTS / "confirmation.csv") if r["kind"] == "field"]
    listed = [r for r in rows if r["truth"] in SPECIES]

    def macro(arm, column):
        hits = {}
        for r in listed:
            if r["arm"] == arm:
                hits.setdefault(r["truth"], []).append(int(r[column]))
        big = [sum(v) / len(v) for v in hits.values() if len(v) >= 5]
        return len(big), round(100 * sum(big) / len(big))

    assert macro("E014", "hit") == (17, 67) and macro("E014", "family") == (17, 88)
    assert macro("E013", "hit") == (17, 60) and macro("E013", "family") == (17, 82)
    mine = [r for r in listed if r["arm"] == "E014"]
    assert len(mine) == 147 and sum(int(r["hit"]) for r in mine) == 98
    assert sum(r["truth"] in (r["guess"], r["second"]) for r in mine) == 132
    away = [r for r in rows if r["truth"] not in SPECIES and r["arm"] == "E014"]
    assert (sum(int(r["accepted"]) for r in away), len(away)) == (25, 26)


def test_reported_lengths_and_own_skulls_match_their_tables():
    small = ("Mustela nivalis", "Mustela erminea", "Mustela putorius")
    gain = [r for r in read(RESULTS / "length-gain.csv") if r["truth"] in small]
    right = {
        how: sum(float(r["species"]) for r in gain if r["length"] == how)
        for how in ("none", "exact", "rough")
    }
    assert right["none"] == 40 and right["exact"] == 45 and round(right["rough"]) == 41
    own = [
        r for r in read(RESULTS / "own.csv") if r["listed"] == "1" and r["input"] == "cutout"
    ]
    for how, hits in (("none", 8), ("exact", 12)):
        mine = [r for r in own if r["length"] == how]
        assert len(mine) == 13 and sum(int(r["hit"]) for r in mine) == hits
    birds = [
        r for r in read(RESULTS / "own.csv") if r["listed"] == "0" and r["length"] == "none"
    ]
    assert [r["truth"] for r in birds if r["accepted"] == "1"] == ["Phocoena phocoena"]
