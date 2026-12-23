"""Search iNaturalist for photographed bones, politely and only once per page.

A search is a name and a query. Every page is cached under its name, so later code reads the
same leads without the network. Metadata only; photographs are fetched elsewhere.
"""

import gzip
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode

API = "https://api.inaturalist.org/v2/observations"
FIELDS = (
    "(id:!t,created_at:!t,quality_grade:!t,place_ids:!t,description:!t,user:(id:!t),"
    "num_identification_agreements:!t,num_identification_disagreements:!t,"
    "taxon:(id:!t,name:!t,ancestor_ids:!t),photos:(url:!t,license_code:!t,attribution:!t))"
)
PER_PAGE = 200
EUROPE = 97391
MAMMALS = 40151
BONE = dict(term_id=22, term_value_id=27)
DEAD = dict(term_id=17, term_value_id=19)
PAUSE = 1.5  # seconds after each request, so three workers stay below the public limit


def page(root, name, query, n, fetch=False):
    """One page of results, or None when it is neither cached nor wanted."""
    path = Path(root) / f"{name}-{n}.json.gz"
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    if not fetch:
        return None
    asked = dict(photos="true", per_page=PER_PAGE, page=n, order_by="created_at", order="desc")
    url = API + "?" + urlencode(asked | dict(fields=FIELDS) | query)
    cmd = [
        "curl",
        "-fsS",
        "--compressed",
        "--max-time",
        "90",
        "--retry",
        "3",
        "--retry-delay",
        "15",
    ]
    raw = subprocess.check_output([*cmd, url])
    found = json.loads(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_bytes(gzip.compress(raw, mtime=0))
    part.replace(path)
    time.sleep(PAUSE)
    return found


def search(root, name, query, pages, fetch=False):
    """Results of up to so many pages, newest first, and how many there are in all."""
    found, total = [], None
    for n in range(1, pages + 1):
        data = page(root, name, query, n, fetch)
        if data is None:
            break
        total = data["total_results"]
        found += data["results"]
        if n * PER_PAGE >= total:
            break
    return found, total


def sweep(root, name, query, above, below, fetch=False):
    """Every result with an id between two numbers, oldest first, however many there are.

    The public search stops at ten thousand results, so each page starts after the last id seen.
    """
    found, last, n = [], above, 1
    while True:
        band = dict(id_above=last, id_below=below, order_by="id", order="asc", page=1)
        data = page(root, name, query | band, n, fetch)
        if data is None:
            raise FileNotFoundError(f"{name} page {n} is not cached")
        found += data["results"]
        # A page may hold a few less than asked for, so only the number still to come ends the band.
        if not data["results"] or data["total_results"] <= len(data["results"]):
            return found
        last, n = data["results"][-1]["id"], n + 1


def label_of(result, taxa):
    """The listed name whose taxon this is, or lies below it. taxa maps names to ids."""
    lineage = {result["taxon"]["id"], *(result["taxon"].get("ancestor_ids") or [])}
    names = [k for k, i in taxa.items() if i in lineage]
    if len(names) > 1:
        raise ValueError("Overlapping taxa " + str(names))
    return names[0] if names else None


def in_europe(result):
    return EUROPE in (result.get("place_ids") or [])


def photos(result, label, most):
    """One row per photograph, in the form the locked sets keep."""
    for i, p in enumerate(result["photos"][:most]):
        yield dict(
            label=label,
            kind="field",
            source="iNaturalist",
            record=str(result["id"]),
            photo=i,
            catalog=f"observer {result['user']['id']}",
            created=result["created_at"][:10],
            grade=result["quality_grade"],
            europe=in_europe(result),
            url=p["url"].replace("/square.", "/large."),
            thumb=p["url"].replace("/square.", "/small."),
            rights=(p["license_code"] or "all rights reserved").removeprefix("cc-"),
            credit=p["attribution"],
        )
