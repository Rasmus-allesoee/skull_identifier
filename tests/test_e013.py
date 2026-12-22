"""Optional measurements, reference mixing and the reported E013 tables."""

import csv
import importlib
import json
import math
from pathlib import Path

import pytest

from skullid import evidence

HERE = Path("experiments/E013-size-finders")
RESULTS = Path("results/E013")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return importlib.import_module


def lengths():
    return evidence.fit_lengths([36, 37, 38, 47, 48, 49], list("aaabbb"))


def test_missing_length_changes_nothing():
    scores = dict(a=0.4, b=0.5)
    plain = evidence.posterior(scores, 32)
    assert evidence.posterior(scores, 32, evidence.length_terms(lengths(), None)) == plain
    assert math.isclose(sum(plain.values()), 1) and plain["b"] > plain["a"]


def test_length_can_overrule_a_close_call_but_a_typo_cannot_veto():
    term = evidence.length_terms(lengths(), 37)

    def best(scores):
        found = evidence.posterior(scores, 32, term)
        return max(found, key=found.get)

    assert best(dict(a=0.50, b=0.52)) == "a"
    assert best(dict(a=0.1, b=0.9)) == "b"


def test_rough_and_regional_lengths_say_less():
    model = lengths()

    def odds(m, how):
        terms = evidence.length_terms(m, 37, how)
        return terms["a"] / terms["b"]

    assert odds(model, "exact") > odds(model, "rough") > 1
    assert odds(model, "exact") > odds(model | dict(regional=0.1), "exact") > 1


def test_impossible_lengths_are_refused():
    with pytest.raises(ValueError):
        evidence.length_terms(lengths(), 0)
    with pytest.raises(ValueError):
        evidence.fit_lengths([30, 40], ["a", "b"])


def test_review_is_complete_and_every_hold_has_a_reason():
    review = read(HERE / "review.csv")
    kept = [r for r in review if r["status"] == "keep"]
    assert len(review) == 108 and len(kept) == 102
    assert all(r["note"] for r in review if r["status"] == "hold")
    assert all(len(json.loads(r["box"])) == 4 for r in review)


def test_observers_never_lend_references_to_their_own_skulls(script):
    pytest.importorskip("numpy")
    sources = script("sources13")
    fresh = dict(set=sources.FRESH, source="iNaturalist", kind="field")
    others = [
        fresh | dict(key="1", catalog="observer 1"),
        fresh | dict(key="2", catalog="observer 1"),
        fresh | dict(key="3", catalog="observer 2"),
        dict(key="4", catalog="x", set="old", source="USNM", kind="collection"),
    ]
    lent = {name: {r["key"] for r in lend(others[0])} for name, lend in sources.arms(others)}
    assert lent["Naturalis only"] == set()
    assert lent["fresh finds"] == {"3"}
    assert lent["all, own source out"] == {"4"}
    assert lent["all, own source in"] == {"3", "4"}


def test_frozen_recipe_follows_the_amended_rule():
    table = read(RESULTS / "mixtures.csv")
    frozen = json.loads((HERE / "frozen.json").read_text())
    assert len(table) == 27
    best = max(table, key=lambda r: float(r["species"]))
    assert int(best["false_fox"]) <= 4
    rgb = next(
        r
        for r in table
        if (r["input"], r["style"], r["balanced"], r["borrowed"])
        == ("rgb", "synthetic", "False", "False")
    )
    assert float(best["uncovered"]) >= float(rgb["uncovered"])
    assert (best["input"], best["style"]) == (frozen["input"], frozen["style"])
    assert (best["balanced"], best["borrowed"]) == (
        str(frozen["balanced"]),
        str(frozen["borrowed"]),
    )


def test_reported_numbers_match_their_tables():
    first = [r for r in read(RESULTS / "predictions.csv") if r["recipe"] == "rgb"]
    fox = "Vulpes vulpes"
    assert sum(r["guess"] == fox == r["truth"] for r in first) == 37
    false = [r["truth"] for r in first if r["guess"] == fox != r["truth"]]
    assert len(false) == 18 and all(k.startswith("Martes") for k in false)
    chosen = read(RESULTS / "chosen-predictions.csv")
    wrong = [(r["truth"], r["guess"]) for r in chosen if r["truth"] != r["guess"]]
    assert (len(chosen), len(wrong)) == (202, 23)
    assert sum(a.startswith("Martes") and b.startswith("Martes") for a, b in wrong) == 12
    assert len(read(RESULTS / "lengths.csv")) == 106 + 39 + 13
