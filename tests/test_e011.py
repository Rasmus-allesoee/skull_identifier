"""Shared harness exactness and offline checks of the independent E011 panel."""

import csv
import importlib
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean

import pytest
from PIL import Image

from skullbench.common import dhash, distances, lock, orientations
from skullbench.evaluate import compare_groups, winners

HERE = Path("experiments/E011-independent")
RESULTS = Path("results/E011")


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return importlib.import_module


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def test_winners_match_enumeration_with_ties():
    draws = {"b": [0.5, 0.2, 0.2], "a": [0.5, 0.1], "c": [0.2, 0.5]}
    brute = Counter()
    for combo in product(*draws.values()):
        scores = dict(zip(draws, combo, strict=True))
        brute[min(scores, key=lambda k: (-scores[k], k))] += 1
    total = sum(brute.values())
    assert winners(draws) == pytest.approx({k: brute[k] / total for k in draws})


def test_label_without_targets_still_competes():
    train = [dict(key="a", label="A", collection="X"), dict(key="b", label="B", collection="X")]
    query = [dict(key="q", label="A", collection="Y")]
    features = {"a": {"m": [1, 0]}, "b": {"m": [0, 1]}, "q": {"m": [0.1, 1]}}
    ((_, _, dist),) = compare_groups(train, query, features, 1, ["m"], candidates="AB")
    assert dist == {"A": 0, "B": 1}


def test_reflected_duplicates_are_close():
    im = Image.linear_gradient("L").rotate(30).convert("RGB")
    flipped = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    ((d, _, _),) = distances(dict(a=orientations(im), b=orientations(flipped)), {"b"})
    assert d <= 2 < (dhash(im) ^ dhash(flipped)).bit_count()
    assert lock(dict(a=1, b=2)) == lock(dict(b=2, a=1))


def test_name_search_does_not_assign_relatives(script):
    found = [
        dict(taxon=dict(name=n)) for n in ("Martes martes", "Martes foina", "Pekania pennanti")
    ]
    kept = script("probe").exact("Martes martes", dict(results=found))
    assert [r["taxon"]["name"] for r in kept] == ["Martes martes"]


def test_museum_titles_overrule_the_occurrence_name(script, monkeypatch):
    freeze = script("freeze11")
    titles = [
        "USNM 1 Tupaia tana bunoae Cranium ventral",
        "Callosciurus; USNM 1; Skull, ventral",
    ]
    record = dict(key=7, media=[dict(title=t) for t in titles])
    monkeypatch.setattr(freeze, "museum", lambda label: [record])
    assert freeze.conflicts("Callosciurus notatus", "7") == ["Tupaia tana"]


def test_panel_matches_review_and_tables(script):
    review = {r["key"]: r for r in read(HERE / "review.csv")}
    kept = {k for k, r in review.items() if r["status"] == "keep"}
    assert len(review) == 58 and len(kept) == 52
    withdrawn = script("freeze11").WITHDRAWN
    assert withdrawn < kept
    kept -= withdrawn
    assert all(r["note"] for r in review.values() if r["status"] == "hold")
    rows = read(RESULTS / "predictions.csv")
    groups = defaultdict(set)
    for r in rows:
        groups[r["depth"], r["pose"], r["arm"]].add(r["key"])
    assert all(g == kept for g in groups.values())
    coverage = read(RESULTS / "coverage.csv")
    assert sum(int(r["scored"]) for r in coverage) == 51
    assert sum(int(r["reserve"]) for r in coverage) == 20


def test_reported_panels_and_decision_follow_predictions():
    main = [r for r in read(RESULTS / "predictions.csv") if r["depth"] == "all"]
    main = [r for r in main if r["pose"] == "photographed"]

    def recall(arm, kind):
        cells = defaultdict(list)
        for r in main:
            if (r["arm"], r["kind"]) == (arm, kind):
                cells[r["truth"]].append(float(r["hit"]))
        return cells

    panels = {
        r["panel"]: r
        for r in read(RESULTS / "panels.csv")
        if (r["depth"], r["pose"]) == ("all", "photographed")
    }
    scores = {}
    for arm in ("rgb", "fusion"):
        cells = {k: v for k, v in recall(arm, "collection").items() if len(v) > 1}
        scores[arm] = cells
        assert mean(map(mean, cells.values())) == pytest.approx(
            float(panels["collections"][arm])
        )
        fox = mean(recall(arm, "field")["Vulpes vulpes"])
        assert fox == pytest.approx(float(panels["field fox"][arm]))
    lost = [
        k
        for k, v in scores["rgb"].items()
        if len(v) >= 5 and mean(v) > mean(scores["fusion"][k])
    ]
    assert lost == ["Sundasciurus tenuis"]  # The frozen rule therefore keeps RGB.


def test_every_bank_fox_shares_one_backdrop():
    rows = read(RESULTS / "backdrops.csv")
    grid = {r["label"]: int(r["skulls"]) for r in rows if r["backdrop"] == "blue grid"}
    assert grid == {"Vulpes vulpes": 8, "Sciurus vulgaris": 1}
    assert sum(int(r["skulls"]) for r in rows) == 106
