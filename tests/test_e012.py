"""Locked image sets, reference mixing and the reported E012 tables."""

import csv
import importlib
import json
from pathlib import Path

import pytest
from PIL import Image

from skullbench import sets
from skullbench.masks import on_black
from skullid.encoders import SPECS

HERE = Path("experiments/E012-transfer")
RESULTS = Path("results/E012")


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return importlib.import_module


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def example():
    crop, mask = Image.new("RGB", (4, 2), "white"), Image.new("L", (4, 2))
    mask.putpixel((1, 1), 255)
    return [dict(key="a", label="A")], dict(a=crop), dict(a=mask)


def test_locked_set_round_trips_and_refuses_drift(tmp_path):
    records, crops, masks = example()
    places = dict(root=tmp_path / "bank", locks=tmp_path)
    sets.save("s", records, crops, masks, **places)
    loaded, images, _ = sets.load("s", **places)
    assert loaded == records and images["a"].tobytes() == crops["a"].tobytes()
    changed = crops["a"].copy()
    changed.putpixel((0, 0), (0, 0, 0))
    changed.save(tmp_path / "bank/s/crops/a.png")
    with pytest.raises(ValueError, match="drift"):
        sets.load("s", **places)


def test_locked_set_needs_one_crop_and_mask_per_specimen():
    records, crops, masks = example()
    with pytest.raises(ValueError):
        sets.fingerprint(records * 2, crops, masks)
    with pytest.raises(ValueError):
        sets.fingerprint(records, crops, {})


def test_on_black_keeps_only_the_masked_skull():
    _, crops, masks = example()
    out = on_black(crops["a"], masks["a"])
    assert out.getpixel((1, 1)) == (255, 255, 255)
    assert (
        sum(
            p != (0, 0, 0)
            for p in map(out.getpixel, ((x, y) for x in range(4) for y in (0, 1)))
        )
        == 1
    )


def test_added_references_never_share_the_tested_source(script):
    score = script("score12")
    bank = [dict(key="n", source="RMNH")]
    panel = [
        dict(key=k, source=s)
        for k, s in (("u", "USNM"), ("v", "USNM"), ("m", "MVZ"), ("o", "NHMO"))
    ]
    keys = lambda style, q: {r["key"] for r in score.references(style, bank, panel, panel[q])}  # noqa: E731
    assert keys("naturalis", 0) == {"n"}
    assert keys("other sources", 0) == {"n", "m", "o"}
    assert keys("other sources", 2) == {"n", "u", "v"}  # One-fox museums leave together.
    assert keys("same source", 0) == {"n", "v", "m", "o"}


def test_every_encoder_is_pinned():
    assert all(len(s.sha) == 64 for s in SPECS.values())
    assert len({s.sha for s in SPECS.values()}) == len(SPECS)


def test_confirmation_review_is_complete():
    review = read(HERE / "review.csv")
    kept = [r for r in review if r["status"] == "keep"]
    assert len(review) == 56 and len(kept) == 49
    assert all(r["note"] for r in review if r["status"] == "hold" or r["quality"] == "hard")
    assert all(len(json.loads(r["box"])) == 4 for r in kept)


def test_whitening_suppresses_style_but_keeps_species():
    np = pytest.importorskip("numpy")
    from skullid import whiten

    rng = np.random.default_rng(1)
    labels = np.repeat(["a", "b"], 6)
    # Species differ slightly on axis 0. Renderings differ strongly on axis 1.
    views = np.zeros((12, 4, 6))
    views[..., 5] = 1
    views[..., 0] = np.where(labels == "a", 0.15, -0.15)[:, None]
    views[..., 1] = np.array([-1.0, -0.4, 0.4, 1.0])
    views += rng.normal(scale=0.02, size=views.shape)
    a, b = views[0, 0], views[6, 0]
    a_restyled = views[1, 3]
    plain = whiten.unit(np.stack([a, b, a_restyled]))
    assert plain[0] @ plain[1] > plain[0] @ plain[2]
    after = whiten.apply(whiten.fit(views, labels, 0.01), np.stack([a, b, a_restyled]))
    assert after[0] @ after[2] > after[0] @ after[1] + 0.5  # The order flips clearly.
    with pytest.raises(ValueError):
        whiten.fit(views, labels, 0)


def test_guards_catch_a_style_that_becomes_a_species(script):
    """Finder references that are nearly all foxes look fine until they stay in."""
    score = script("score12")
    squirrel = "Callosciurus notatus"

    def rows(lever, references, squirrel_guess, fox_hit):
        head = dict(lever=lever, encoder="dinov2-s", input="rgb", references=references)
        for _ in range(6):
            yield head | dict(
                kind="collection",
                truth=squirrel,
                guess=squirrel_guess,
                hit=float(squirrel_guess == squirrel),
            )
        for _ in range(4):
            guess = score.FOX if fox_hit else squirrel
            yield head | dict(kind="field", truth=score.FOX, guess=guess, hit=float(fox_hit))

    predictions = [
        *rows("plain", "naturalis", squirrel, False),
        *rows("better", "other sources", squirrel, True),
        *rows("better", "same source", score.FOX, True),
        *rows("safe", "other sources", squirrel, True),
        *rows("safe", "same source", squirrel, True),
    ]
    naturalis = [
        dict(lever=k, encoder="dinov2-s", input="rgb", n=10, correct=8)
        for k in ("plain", "better", "safe")
    ]
    found = {(r["lever"], r["references"]): r for r in score.summarise(predictions, naturalis)}
    assert found["better", "other sources"]["fails"] == "deployed"
    assert not found["better", "other sources"]["eligible"]
    assert found["safe", "other sources"]["eligible"]
    assert not found["safe", "same source"]["eligible"]  # Never a transfer result.


def test_frozen_setting_follows_the_written_rule():
    settings = read(RESULTS / "settings.csv")
    fields = ("lever", "encoder", "input", "references")
    eligible = [r for r in settings if r["eligible"] == "True"]
    assert [tuple(r[f] for f in fields) for r in eligible] == [
        ("plain", "dinov2-s", "rgb", "naturalis")
    ]
    tested = [
        r for r in settings if r["fails"] == "species" and r["references"] != "same source"
    ]
    best = max(tested, key=lambda r: float(r["score"]))
    frozen = json.loads((HERE / "frozen.json").read_text())
    assert all(best[f] == frozen[f] for f in fields)


def test_reported_confirmation_matches_its_table():
    rows = read(RESULTS / "confirmation.csv")
    review = {r["key"] for r in read(HERE / "review.csv") if r["status"] == "keep"}
    assert {r["key"] for r in rows} == review

    def hits(label, arm):
        return sum(float(r[arm]) for r in rows if r["truth"] == label)

    fox, squirrel = "Vulpes vulpes", "Callosciurus notatus"
    assert (hits(fox, "reference"), hits(fox, "change")) == (4, 23)
    assert (hits(squirrel, "reference"), hits(squirrel, "change")) == (3, 18)
    assert not any(r["change_guess"] == fox != r["truth"] for r in rows)
    late = [r for r in rows if r["after_snapshot"] == "True"]
    assert len(late) == 15 and sum(float(r["change"]) for r in late) == 11
