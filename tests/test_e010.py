"""Offline checks for independent skull groups, view routing and paired denominators."""

import csv
import importlib
from collections import Counter
from pathlib import Path
from statistics import mean

import pytest

HERE = Path("experiments/E010-views")
RESULTS = Path("results/E010")


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return importlib.import_module("score10")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def test_view_change_and_pair_order(study):
    pal, side = [3, 0], [0, 8]
    train = study.arms(pal, side, False)
    query = study.arms(pal, side, True)
    assert train["both"] == query["both"] == (1, 0, 0, 1)
    assert train["pal_side"] == query["side_pal"] == pal
    assert train["side_pal"] == query["pal_side"] == side
    assert train["pal"] == query["pal"] == pal
    assert train["side"] == query["side"] == side


def test_mixed_still_checks_physical_individual(study):
    a = dict(key="a", label="A", collection="X")
    b = dict(key="b", label="A", collection="X")
    with pytest.raises(ValueError, match="Overlapping"):
        list(study.compare([a], [b], {}, 1))
    for pool in ([a], [b, b]):
        with pytest.raises(ValueError, match="Overlapping"):
            list(study.compare_groups(pool, [a], {}, 1, ["pal"], candidates=["A"]))


def test_pair_coverage_and_splits(study):
    reviews = read(HERE / "cached.csv") + read(HERE / "add.csv")
    kept = {r["key"] for r in reviews if r["status"] == "keep"}
    assert len(kept) == 23 and len({r["key"] for r in reviews}) == 81
    assert all(r["mark"] == "none" for r in reviews if r["key"] in kept)
    coverage = read(RESULTS / "coverage.csv")
    for r in coverage:
        assert int(r["cached"]) + int(r["fetched"]) == sum(
            int(r[k]) for k in ("paired", "marked", "other_holds")
        )
    paired = read(RESULTS / "paired.csv")
    group = [
        dict(key=r["group"], label=r["truth"], collection=r["target"])
        for r in paired
        if r["model"] == "rgb" and r["panel"] == "mixed"
    ]
    assert {r["key"] for r in group} == kept
    expected = Counter()
    for panel, d, train, test in study.plans(group):
        assert not {r["key"] for r in train} & {r["key"] for r in test}
        if panel != "mixed":
            assert not {r["collection"] for r in train} & {r["collection"] for r in test}
        counts = Counter(r["label"] for r in train)
        assert len(counts) == {"transfer": 4, "binary": 2, "mixed": 6}[panel]
        assert min(counts.values()) >= (d or 1)
        for q in test:
            for model in ("rgb", "fusion"):
                expected[panel, str(d or "all"), q["key"], model] += 1
    assert all(n == 1 for n in expected.values())
    assert Counter((r["panel"], r["depth"], r["group"], r["model"]) for r in paired) == expected


def test_transfer_average_and_full_depth_predictions(study):
    paired = read(RESULTS / "paired.csv")
    assert len(paired) == 182
    for r in paired:
        for arm in study.ARMS:
            assert 0 <= float(r[arm]) <= 1
            if r["depth"] == "all":
                assert float(r[arm]) == int(r[arm + "_mode"] == r["truth"])
    for row in read(RESULTS / "summary.csv"):
        if row["target"] != "mean":
            continue
        scores = [r for r in paired if all(r[k] == row[k] for k in ("panel", "depth", "model"))]
        cells = {(r["target"], r["truth"]) for r in scores}
        assert len(cells) == 2 * int(row["species"])
        for arm in study.ARMS:
            macro = mean(
                mean(float(r[arm]) for r in scores if (r["target"], r["truth"]) == c)
                for c in cells
            )
            assert macro == pytest.approx(float(row[arm]), abs=1e-7)
