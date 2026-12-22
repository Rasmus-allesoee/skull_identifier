"""Lead search, view ranking, photo sets, the trained layer and the E015 division."""

import csv
import gzip
import importlib
import json
from collections import Counter
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

from PIL import Image  # noqa: E402

from skullaudit import finds, views  # noqa: E402
from skullbench import sets  # noqa: E402
from skullid import identify, layer  # noqa: E402
from skullid.evidence import posterior, together  # noqa: E402

HERE = Path("experiments/E015-depth")


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return importlib.import_module


def observation(n=1, taxon=2, lineage=(1, 2)):
    photo = dict(url="https://x/7/square.jpg", license_code=None, attribution="(c) someone")
    return dict(
        id=n,
        created_at="2025-01-02T03:04:05+00:00",
        quality_grade="research",
        place_ids=[finds.EUROPE],
        user=dict(id=9),
        taxon=dict(id=taxon, ancestor_ids=list(lineage)),
        photos=[photo] * 3,
    )


def test_a_find_gets_the_listed_name_above_it_and_keeps_its_rights():
    r = observation(taxon=5, lineage=(1, 2, 5))
    assert finds.label_of(r, {"A b": 2, "C d": 3}) == "A b"
    assert finds.label_of(r, {"C d": 3}) is None
    with pytest.raises(ValueError, match="Overlapping"):
        finds.label_of(r, {"A b": 2, "A": 1})
    rows = list(finds.photos(r, "A b", 2))
    assert len(rows) == 2 and rows[1]["photo"] == 1 and rows[0]["europe"]
    assert rows[0]["rights"] == "all rights reserved"
    assert rows[0]["url"].endswith("/large.jpg") and rows[0]["thumb"].endswith("/small.jpg")


def test_a_cached_page_never_needs_the_network(tmp_path):
    assert finds.page(tmp_path, "a", {}, 1) is None
    (tmp_path / "a-1.json.gz").write_bytes(
        gzip.compress(json.dumps(dict(total_results=1, results=[observation()])).encode())
    )
    found, total = finds.search(tmp_path, "a", {}, 5)
    assert total == 1 and found[0]["id"] == 1


def test_the_view_model_separates_and_scores_between_zero_and_one():
    rng = np.random.default_rng(0)
    x = np.r_[rng.normal(1, 0.3, (40, 6)), rng.normal(-1, 0.3, (40, 6))]
    y = np.r_[np.ones(40), np.zeros(40)]
    score = views.score(views.train(x, y, np.ones(80)), x)
    assert score[:40].min() > score[40:].max() and 0 <= score.min() <= score.max() <= 1


def test_a_photo_set_round_trips_and_refuses_another_file(tmp_path):
    places = dict(root=tmp_path / "bank", locks=tmp_path)
    crop = Image.new("RGB", (40, 20), "white")
    sets.save_photos("s", [dict(key="a")], dict(a=crop), **places)
    records, crops, masks = sets.load("s", **places)
    assert records == [dict(key="a")] and crops["a"].size == (40, 20) and not masks
    Image.new("RGB", (40, 20), "black").save(tmp_path / "bank/s/crops/a.jpg")
    with pytest.raises(ValueError, match="drift"):
        sets.load("s", **places)


def toy():
    rng = np.random.default_rng(1)
    labels = np.repeat([0, 1, 2], (30, 10, 5))
    z = np.eye(3, 8)[labels] + rng.normal(0, 0.4, (45, 8))
    return z, labels


def test_a_strong_penalty_returns_the_averages_and_a_weak_one_fits():
    z, labels = toy()
    start = np.zeros((3, 8))
    weight = layer.balanced(labels)
    w, _ = layer.train(z, labels, weight, start, 1e4)
    assert np.abs(w).max() < 1e-3
    w, b = layer.train(z, labels, weight, start, 1e-3, rounds=2000)
    assert ((z @ w.T + b).argmax(1) == labels).mean() > 0.9


def test_every_species_and_every_world_inside_it_counts_the_same():
    labels = np.array(["a", "a", "a", "b"])
    places = np.array(["finds", "finds", "museums", "finds"])
    weight = layer.balanced(labels, places)
    assert weight.tolist() == pytest.approx([0.125, 0.125, 0.25, 0.5])


def test_review_notes_read_ranges_and_boxes(script):
    said = script("review15").notes(
        "Vulpes vulpes\n  drop 3 5-7\n  box 2 10 20 90 80|4 0 0 50 50\n"
    )
    assert said["Vulpes vulpes"]["drop"] == {3, 5, 6, 7}
    assert said["Vulpes vulpes"]["box"] == {2: [10, 20, 90, 80], 4: [0, 0, 50, 50]}
    with pytest.raises(ValueError, match="Unknown"):
        script("review15").notes("Vulpes vulpes\n  maybe 3\n")


def test_the_unseen_half_is_fresh_and_never_shares_an_observer(script):
    divide = script("freeze15").divide
    rows = [
        dict(label=k, record=f"{k}{n}", catalog=f"observer {n}", created="2025-01-01")
        for k in ("Vulpes vulpes", "Meles meles")
        for n in range(40)
    ]
    rows += [dict(label="Lynx rufus", record="L", catalog="observer 99", created="2025-01-01")]
    rows += [
        dict(label="Puma concolor", record="P", catalog="observer 98", created="2020-01-01")
    ]
    for r in rows[:5]:
        r["created"] = "2020-01-01"
    half = divide(rows, {"observer 7"})
    sides = {}
    for r in rows:
        where = half[r["label"], r["record"]]
        sides.setdefault(r["catalog"], set()).add(where)
        if where == "confirmation":
            assert r["created"] >= "2024-05-01"
    assert all(len(v & {"reference", "confirmation"}) < 2 for v in sides.values())
    assert sides["observer 7"] == {"reference"}
    count = [half[r["label"], r["record"]] for r in rows if r["label"] == "Meles meles"]
    assert count.count("confirmation") == 12
    assert half["Puma concolor", "P"] == "reserve"  # never taught, and too old to test


def outsider_model(margin=0.0):
    names = np.array(["Lutra lutra", "Meles meles", "Lontra canadensis", "Taxidea taxus"])
    fitted = dict(centre=np.zeros(4), matrix=np.eye(4), names=names, directions=np.eye(4))
    settings = dict(sharpness=8.0, threshold=0.0, margin=margin)
    return fitted, settings | dict(outside=["Lontra canadensis", "Taxidea taxus"])


def test_species_off_the_list_answer_together_as_another_mammal():
    fitted, settings = outsider_model()
    found = identify.answer(fitted, settings, [0.1, 0.0, 1.0, 0.9])
    assert not found.listed and found.other > 0.9
    assert {k for k, _ in found.species} == {"Lutra lutra", "Meles meles"}
    assert "another mammal" in found.text() and "Lontra" not in found.text()
    assert abs(found.other + sum(share for _, share in found.species) - 1) < 1e-9
    known = identify.answer(fitted, settings, [1.0, 0.0, 0.2, 0.0])
    assert known.listed and known.species[0][0] == "Lutra lutra"
    assert "another" not in known.text()


def test_a_margin_makes_the_other_class_more_or_less_eager():
    vector = [1.0, 0.0, 0.95, 0.0]
    assert identify.answer(*outsider_model(-0.5), vector).listed
    assert not identify.answer(*outsider_model(0.5), vector).listed


def test_similarities_of_several_species_add_up_as_probabilities():
    both = together([0.3, 0.1], 16.0)
    shares = posterior(dict(a=0.2, b=both), 16.0)
    apart = posterior(dict(a=0.2, b=0.3, c=0.1), 16.0)
    assert shares["b"] == pytest.approx(apart["b"] + apart["c"])


def test_a_trained_layer_survives_the_model_file(tmp_path):
    fitted, settings = outsider_model()
    fitted["offsets"] = np.array([0.0, 2.0, 0.0, 0.0])
    keep = {k: settings[k] for k in ("sharpness", "threshold", "outside")}
    identify.save(tmp_path / "m.npz", fitted, **keep)
    stored, known = identify.load(tmp_path / "m.npz")
    assert identify.answer(stored, known, [1.0, 0.5, 0, 0]).species[0][0] == "Meles meles"


def table(name):
    with (Path("results/E015") / name).open() as f:
        return list(csv.DictReader(f))


def recall(rows, field):
    """Mean over species with five or more skulls."""
    groups = {}
    for r in rows:
        groups.setdefault(r["truth"], []).append(int(r[field]))
    return np.mean([np.mean(v) for v in groups.values() if len(v) >= 5])


def test_reported_confirmation_matches_its_table():
    rows = table("confirmation.csv")
    reported = {"E014": (72, 88, 114), "E014 deep": (76, 92, 123), "E015": (79, 92, 128)}
    for arm, (species, kin, hits) in reported.items():
        mine = [r for r in rows if r["arm"] == arm and r["listed"] == "1"]
        assert len(mine) == 164 and sum(int(r["hit"]) for r in mine) == hits
        assert round(100 * recall(mine, "hit")) == species
        assert round(100 * recall(mine, "family")) == kin
    away = [r for r in rows if r["arm"].endswith("another mammal") and r["named"] == "0"]
    assert Counter(r["listed"] for r in away) == {"0": 72, "1": 22}
    away = [r for r in rows if r["arm"] == "E015" and r["named"] == "0"]
    assert Counter(r["listed"] for r in away) == {"0": 40, "1": 15}


def test_the_frozen_layer_passes_the_written_rule_and_the_outside_class_does_not():
    frozen = json.loads(Path("experiments/E015-depth/frozen.json").read_text())
    rows = {(r["vectors"], r["layer"]): r for r in table("layers.csv")}
    plain = rows["style suppressed", "None"]
    layer = rows["style suppressed", str(frozen["layer"])]
    assert float(layer["species"]) - float(plain["species"]) >= 0.01
    assert float(layer["family"]) >= float(plain["family"])
    caught = [
        float(r["unknown_caught"])
        for r in table("refusal.csv")
        if r["signal"] == "another mammal" and float(r["allowed"]) <= 0.1
    ]
    assert max(caught) < 0.5 and not frozen["teach"]


def test_every_doubling_of_finds_still_helped():
    for reach in ("30", "60"):
        curve = [float(r["species"]) for r in table("depth.csv") if r["reach"] == reach]
        assert len(curve) > 5 and all(
            b > a + 0.02 for a, b in zip(curve, curve[1:], strict=False)
        )


def test_reported_own_skulls_match_their_table():
    rows = [r for r in table("own.csv") if r["input"] == "cutout"]
    count = lambda how: sum(int(r["hit"]) for r in rows if r["length"] == how)  # noqa: E731
    assert (count("none"), count("exact")) == (6, 10)
    assert all(r["accepted"] == "0" for r in rows if r["listed"] == "0")
