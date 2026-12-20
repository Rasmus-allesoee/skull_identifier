"""E003 must count dangerous releases separately from the price of abstention."""

import importlib
from pathlib import Path

import pytest


@pytest.fixture
def modules(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E003-triage").resolve()))
    return importlib.import_module("gate"), importlib.import_module("evaluate")


def test_routing(modules):
    gate, _ = modules
    plain = (400, 0.4, 0.8, 0.25, 0.3)
    assert gate.accept("p", plain)
    assert not gate.accept("l", plain)
    assert not gate.accept("p", None)
    assert gate.flags((400, 0.4, 0.8, 0.25, 0.6)) == ["stroke"]
    assert gate.flags((400, 0.4, 0.1, 0.7, 0.3)) == ["hollow", "edge"]


def test_cost(modules):
    _, ev = modules

    def case(key, flag, auto, call, hazard):
        return ev.combine(
            dict(id=key, flags=flag, conservative=auto, pixel=int(not flag)),
            dict(call=call),
            dict(hazards=hazard, mark="number" if "ink" in hazard else "none"),
        )

    rows = [
        case("01l", "stroke", 0, "hold", "none"),
        case("01p", "", 1, "accept", "none"),
        case("02l", "missing", 0, "missing", "missing"),
        case("02p", "", 1, "reject", "card|ink"),
    ]
    r = ev.summary(rows, "hybrid")
    assert r["unsafe"] == r["card"] == r["ink"] == 1
    assert r["lost"] == r["specimens"] == r["reviews"] == 1
    assert r["pairs"] == 0
    assert ev.summary(rows, "assisted")["unsafe"] == 0


def test_snapshot(modules):
    import csv

    _, ev = modules
    ink = importlib.import_module("ink")
    here = Path("experiments/E003-triage")
    refs = ev.table(here / "reference.csv")
    calls = ev.table(here / "first.csv")
    out = Path("results/E003")
    rows = ev.table(out / "views.csv")
    rebuilt = []
    for key, r in rows.items():
        rule = {k: r[k] for k in ("id", "collection", "flags", "pixel", "conservative")}
        result = ev.combine(rule, calls[key], refs[key])
        assert r == {k: str(v) for k, v in result.items()}
        rebuilt.append(result)
    with (out / "summary.csv").open() as f:
        for record in csv.DictReader(f):
            group = record.pop("group")
            subset = [r for r in rebuilt if group in ("all", r["collection"])]
            assert record == {
                k: str(v) for k, v in ev.summary(subset, record["method"]).items()
            }
    with (out / "ink.csv").open() as f:
        assert list(csv.DictReader(f)) == [
            {k: str(v) for k, v in d.items()} for d in ink.analyze(rows, refs)
        ]
