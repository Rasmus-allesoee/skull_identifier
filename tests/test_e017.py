import gzip
import json

import numpy as np
import pytest

from skullaudit import commons, finds
from skullbench import photos, tell, wide
from skullid import identify


def test_sweep_goes_on_after_a_short_page(tmp_path):
    """iNaturalist sometimes returns fewer results than asked for in the middle of a search."""
    pages = [([3, 5], 5), ([8], 3), ([9, 12], 2)]
    for n, (ids, left) in enumerate(pages, 1):
        text = json.dumps(dict(total_results=left, results=[dict(id=i) for i in ids]))
        (tmp_path / f"bones-{n}.json.gz").write_bytes(gzip.compress(text.encode()))
    found = finds.sweep(tmp_path, "bones", {}, 0, 20)
    assert [r["id"] for r in found] == [3, 5, 8, 9, 12]


def test_sweep_refuses_a_gap(tmp_path):
    with pytest.raises(FileNotFoundError):
        finds.sweep(tmp_path, "bones", {}, 0, 20)


def test_sweep_asks_for_the_first_page_after_the_last_id(tmp_path, monkeypatch):
    """A moving start and a growing page number together would skip records."""
    asked, left = [], [[3, 5], [8, 9]]

    def answer(root, name, query, n, fetch):
        asked.append((query["id_above"], query["page"]))
        ids = left[len(asked) - 1]
        return dict(
            total_results=4 if len(asked) == 1 else 2, results=[dict(id=i) for i in ids]
        )

    monkeypatch.setattr(finds, "page", answer)
    assert len(finds.sweep(tmp_path, "bones", {}, 0, 20, True)) == 4
    assert asked == [(0, 1), (5, 1)]


def test_a_server_that_asks_for_a_pause_gets_it(monkeypatch):
    """Commons once answered 429 with a waiting time and the first version kept asking."""
    clock, slept = [100.0], []
    monkeypatch.setattr(photos.time, "time", lambda: clock[0])
    monkeypatch.setattr(
        photos.time, "sleep", lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s))
    )
    gate = photos.Gate(gap=1.0)
    gate()
    gate()
    gate.shut(600)
    gate()
    assert slept == [1.0, 600.0]


@pytest.mark.parametrize(
    "told, wait", [("600", 600), (None, 60), ("Wed, 23 Dec", 60), ("99999", 1800)]
)
def test_patience_reads_the_waiting_time(told, wait):
    answer = type("Answer", (), dict(headers={} if told is None else {"retry-after": told}))
    assert photos.patience(answer) == wait


def test_commons_titles_give_number_view_and_part():
    p = commons.parts(
        "File:Naturalis Biodiversity Center - ZMA.MAM.10365.c_lat_-_Mustela_erminea_L._-_skull.jpeg"
    )
    assert (p["number"], p["view"], p["part"]) == ("ZMA.MAM.10365.c", "lat", "skull")
    assert commons.parts("File:Fox skull.jpg") is None


def test_commons_is_asked_for_a_prepared_size():
    url = "https://upload.wikimedia.org/wikipedia/commons/a/ab/Skull.jpeg"
    small = (
        "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/Skull.jpeg/1280px-Skull.jpeg"
    )
    assert commons.smaller(url, 1800) == small
    assert commons.smaller(url, 1000).endswith("/960px-Skull.jpeg")
    assert commons.smaller(url, 400) == url


def test_photographs_are_found_again_in_archives_and_folders(tmp_path):
    (tmp_path / "in/set-1").mkdir(parents=True)
    (tmp_path / "in/set-1/a.jpg").write_bytes(b"loose")
    shards = photos.Shards(tmp_path / "in/crops")
    shards.add("crops/7.jpg", b"packed")
    shards.close()
    places = photos.index(photos.nearby(tmp_path / "in", tmp_path / "out"))
    assert {k: photos.read(v) for k, v in places.items()} == {
        "set-1/a.jpg": b"loose",
        "crops/7.jpg": b"packed",
    }


def test_a_source_can_be_left_out_without_its_reviewed_photographs():
    row = dict(label="fox", view="side")
    rows = [
        *(row | dict(role="teach", world="finds", reviewed="0") for _ in range(5)),
        *(row | dict(role="teach", world="naturalis", reviewed="0") for _ in range(5)),
        row | dict(role="teach", world="naturalis", reviewed="1"),
        row | dict(role="check", world="naturalis", reviewed="1"),
    ]
    assert wide.share(rows, 3).tolist().count(True) == 3 + 3 + 1
    assert wide.share(rows, 99, ["naturalis"]).nonzero()[0].tolist() == [0, 1, 2, 3, 4, 10, 11]


def test_a_model_names_the_encoder_it_was_fitted_on(tmp_path):
    fitted = dict(
        centre=np.zeros(2), matrix=np.eye(2), names=["Meles meles"], directions=np.eye(2)[:1]
    )
    identify.save(tmp_path / "m.npz", fitted, "dinov2-b", sharpness=16.0)
    settings = identify.load(tmp_path / "m.npz")[1]
    assert identify.weights_of(settings) == identify.WEIGHTS / "dinov2-b.onnx"


def test_recall_counts_every_species_once_and_leaves_out_rare_ones():
    table = (
        [dict(truth="a", hit=1)] * 90
        + [dict(truth="b", hit=0)] * 10
        + [dict(truth="c", hit=0)] * 2
    )
    found = tell.groups(table)
    assert tell.mean_of(found, 5) == 0.5
    low, high = tell.interval([found], np.random.default_rng(0), 5, 50)
    assert low == high == 0.5
    assert tell.sign(0, 0) == 1 and tell.sign(10, 0) < 0.01 < tell.sign(6, 4)


def test_shortage_among_finds_is_explained_away():
    """A species that only museums have must not be pushed away from finds by those who photograph its look-alike."""
    where, logs = wide.odds(
        np.array([0, 0, 1, 1, 2]), np.array([True, True, False, True, False]), np.ones(5), 3
    )
    assert where.tolist() == [1, 1, 0, 1, 0]
    assert logs[1].tolist() == [0.0, np.log(0.5), -30.0]
    assert logs[0].tolist() == [-30.0, 0.0, 0.0]


def test_every_kind_of_photograph_has_its_own_rivals():
    from skullbench import tune

    rows = [
        dict(name="finds/1.jpg", world="finds"),
        dict(name="pasted/2.jpg", world="finds"),
        dict(name="museum/3.jpg", world="naturalis"),
    ]
    kinds = [tune.kind(r) for r in rows]
    assert kinds == ["finds", "pasted", "museum"]
    assert tune.kind(dict(name="laid/4.jpg", world="scans")) == "scans"
    at, share = tune.shares(np.array([0, 1, 1]), kinds, np.array([0.5, 0.2, 0.3]), 3)
    assert at.tolist() == [0, 2, 1]
    assert share.tolist() == [[1, 0, 0], [0, 1, 0], [0, 1, 0]]


def test_kinds_share_the_draws_of_a_species():
    """Many renderings of one skull must not crowd out the few finds of the same species."""
    from skullbench import tune

    row = lambda label, world, trust=1.0: dict(label=label, world=world, trust=trust)  # noqa: E731
    rows = [
        row("a", "finds"),
        row("a", "museums"),
        *[row("a", "scans", 0.1)] * 10,
        row("b", "museums"),
    ]
    share = tune.chances(rows, 0.5, dict(finds=0.6, museum=0.3, scans=0.1), 1)
    assert np.allclose(share[:2] / share[:12].sum(), (0.6, 0.3))
    assert np.isclose(share[12] / share[:12].sum(), 1 / 3**0.5)
    old = tune.chances(rows[:2] + rows[12:], 0.5, 0.6, 1)
    assert np.allclose(old[:2] / old[:2].sum(), (0.6, 0.4))
    # However many names only museums have, finds keep their part of the whole
    fixed = tune.chances(
        rows,
        0.5,
        dict(finds=0.6, museum=0.3, scans=0.1),
        1,
        dict(finds=0.5, museum=0.3, scans=0.2),
    )
    assert (
        np.isclose(fixed[0], 0.5)
        and np.isclose(fixed[2:12].sum(), 0.2)
        and np.isclose(fixed.sum(), 1)
    )
