"""Bounded metadata probe outside Naturalis. No photographs. Restarts from cache."""

import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

CACHE = Path("data/raw/e011")
LIMIT = 80
GBIF = "https://api.gbif.org/v1/"
INAT = "https://api.inaturalist.org/v1/observations"
LABELS = (
    "Callosciurus notatus",
    "Martes foina",
    "Martes martes",
    "Mustela nivalis",
    "Myotis mystacinus",
    "Pipistrellus pipistrellus",
    "Plecotus auritus",
    "Sciurus vulgaris",
    "Sundasciurus tenuis",
    "Vulpes vulpes",
)
SPECIMEN = dict(basisOfRecord="PRESERVED_SPECIMEN", mediaType="StillImage")
# iNaturalist controlled term 22 is evidence of presence, value 27 is bone.
BONE = dict(term_id=22, term_value_id=27, quality_grade="research", photo_license="cc0,cc-by")


def slug(label):
    return label.replace(" ", "-").lower()


def query(file, url, **params):
    path = CACHE / (file + ".json")
    if not path.exists():
        if "--fetch" not in sys.argv:
            raise FileNotFoundError(path)
        if len(list(CACHE.glob("*.json"))) >= LIMIT:
            raise RuntimeError("Request budget reached")
        time.sleep(1.5)
        raw = subprocess.check_output(
            [
                "curl",
                "-fsS",
                "--compressed",
                "--max-time",
                "60",
                url + "?" + urlencode(params, doseq=True),
            ]
        )
        json.loads(raw)
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return json.loads(path.read_bytes())


def taxon(label):
    match = query(
        "match-" + slug(label), GBIF + "species/match", name=label, kingdom="Animalia"
    )
    if match.get("rank") != "SPECIES" or match.get("matchType") != "EXACT":
        raise ValueError(label)
    return match.get("acceptedUsageKey", match["usageKey"])


def institutions(label):
    found = query(
        "facet-" + slug(label),
        GBIF + "occurrence/search",
        taxonKey=taxon(label),
        limit=0,
        facet="institutionCode",
        facetLimit=200,
        **SPECIMEN,
    )
    return {f["name"]: f["count"] for f in found["facets"][0]["counts"]}


def field(label):
    return exact(
        label, query("bone-" + slug(label), INAT, taxon_name=label, per_page=200, **BONE)
    )


def exact(label, found):
    """The name search also returns relatives. Trust only the observation's own taxon."""
    return [r for r in found["results"] if r["taxon"]["name"].split()[:2] == label.split()]


def described(label):
    """Skulls not annotated as bone but mentioned by the observer."""
    params = {k: v for k, v in BONE.items() if not k.startswith("term")}
    return exact(
        label,
        query(
            "skull-" + slug(label), INAT, taxon_name=label, q="skull", per_page=200, **params
        ),
    )


def museum(label):
    """USNM filtered to skull text, since most of its links are ledgers, then all others."""
    key = taxon(label)
    codes = [c for c in institutions(label) if c not in ("usnm", "rmnh", "zma")]
    results = []
    jobs = [("usnm", dict(institutionCode="usnm", q="skull ventral"))]
    if codes:
        jobs.append(("rest", dict(institutionCode=codes)))
    for name, extra in jobs:
        for offset in (0, 300):
            page = query(
                f"{name}-{slug(label)}-{offset}",
                GBIF + "occurrence/search",
                taxonKey=key,
                limit=300,
                offset=offset,
                **SPECIMEN,
                **extra,
            )
            results += page["results"]
            if page["endOfRecords"]:
                break
    return results


if __name__ == "__main__":
    jobs = dict(
        museum=lambda k: len(museum(k)),
        described=lambda k: len(described(k)),
        field=lambda k: len(field(k)),
    )
    for name in [a for a in sys.argv[1:] if a in jobs] or jobs:
        for label in LABELS:
            print(name, label, jobs[name](label), flush=True)
