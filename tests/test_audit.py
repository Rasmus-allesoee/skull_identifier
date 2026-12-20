"""Small synthetic fixtures for the failure modes that change coverage estimates."""

import gzip
import json

import pytest

from skullaudit.inat import summarize
from skullaudit.naturalis import pair_candidates
from skullaudit.report import classify, report, rights

CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"


def example(key=1, name="Vulpes vulpes"):
    return dict(
        key=key,
        datasetKey="fixture",
        institutionCode="test",
        collectionCode="MAM",
        catalogNumber="A",
        species=name,
        individualCount=1,
        preparations="skull (loose bones)",
        media=[
            dict(
                title="skull " + view,
                description="A_" + view,
                identifier=view,
                type="StillImage",
                license=CC0,
            )
            for view in ("lat", "pal")
        ],
    )


@pytest.mark.parametrize(
    ("license", "expected"),
    [
        (CC0, "cc0"),
        ("http://creativecommons.org/licenses/by/3.0/", "by"),
        ("https://example.org/creativecommons.org/licenses/by/4.0/", "review"),
        ("CC BY-NC 4.0", "nc"),
        ("", "review"),
    ],
)
def test_rights(license, expected):
    assert rights(license) == expected


@pytest.mark.parametrize(
    "title",
    [
        "Skull_label_reverse",
        "lower jaw skull",
        "mandible skull",
        "skull 3D model",
        "catalog card skull",
    ],
)
def test_negative_context_beats_skull(title):
    assert classify({"title": title}) == "excluded"


def test_multilingual():
    assert classify({"description": "Crâne dorsal"}) == "explicit"
    assert classify({"title": "dorsal"}) == "view"


def test_pair():
    assert list(pair_candidates([example(), example()])) == [
        ("A", "Vulpes vulpes", "lat", "pal")
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"individualCount": "2"},
        {"individualCount": None},
        {"identificationQualifier": "cf."},
        {"preparations": "skeleton without skull"},
        {"species": "Homo sapiens"},
    ],
)
def test_unsafe_pair(change):
    assert not list(pair_candidates([example() | change]))


def test_asset_identity_and_license():
    for change in (dict(license=""), dict(identifier="lat"), dict(description="B_pal")):
        row = example()
        row["media"][1].update(change)
        assert not list(pair_candidates([row]))


def test_conflicting_labels():
    assert not list(pair_candidates([example(), example(2, "Vulpes lagopus")]))


def test_gbif_duplicate_pages(tmp_path):
    p = tmp_path / "a.gz"
    p.write_bytes(gzip.compress(json.dumps({"results": [example()]}).encode()))
    counts = report([p, p], tmp_path, tmp_path / "q")["counts"]
    assert counts["records"] == counts["voucher_proxies"] == 1
    assert counts["explicit_open_urls"] == 2


def test_inat_mixed_rights(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    r = dict(
        taxon=dict(name="Vulpes vulpes", rank="species"),
        user=dict(id=1),
        photos=[dict(id=2, license_code="cc0"), dict(id=3, license_code="cc-by-nc")],
    )
    summarize({1: r, 2: r}, {})
    data = json.loads((tmp_path / "runs/inat.json").read_text())
    assert data["photos"] == data["observers"] == 1
    assert data["species_rank_observations"] == 2
