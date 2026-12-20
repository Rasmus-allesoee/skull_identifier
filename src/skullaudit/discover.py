"""Cache GBIF Chordata metadata by term and provider, with restartable pages."""

import gzip
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import quote, urlencode

ROOT = Path("data/raw/gbif")
URL = "https://api.gbif.org/v1/occurrence/search?"
BASE = dict(taxon_key=44, basis_of_record="PRESERVED_SPECIMEN", media_type="StillImage")


def page(path, **params):
    if path.exists():
        with gzip.open(path) as f:
            return json.load(f)
    url = URL + urlencode({**BASE, **params})
    time.sleep(1.2)
    raw = subprocess.check_output(
        [
            "curl",
            "-fsSL",
            "--max-time",
            "75",
            "--retry",
            "4",
            "--retry-delay",
            "20",
            "--compressed",
            url,
        ]
    )
    obj = json.loads(raw)
    if "count" not in obj:
        raise ValueError(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(gzip.compress(raw, compresslevel=2, mtime=0))
    tmp.replace(path)
    return obj


def fetch(job):
    term, code, cap = job
    offset = 0
    while offset < cap:
        result = page(
            ROOT / term / quote(code, safe="") / f"{offset}.json.gz",
            q=term,
            institutionCode=code,
            limit=min(300, cap - offset),
            offset=offset,
        )
        offset += len(result["results"])
        if result["endOfRecords"] or not result["results"]:
            break
    return term, code, offset, result["count"]


def main():
    conf = json.loads(Path("configs/discovery.json").read_text())
    jobs = []
    for term in conf["terms"]:
        obj = page(
            ROOT / term / "facets.json.gz",
            q=term,
            limit=0,
            facet="institutionCode",
            facetLimit=1000,
        )
        counts = obj["facets"][0]["counts"]
        print(term, obj["count"], len(counts), flush=True)
        for group in counts:
            code = group["name"]
            if (
                code not in conf["skip"]
                and group["count"] >= conf["min_hits"]
                and code not in ("", ".", "..")
            ):
                jobs.append((term, code, conf["max_per_institution_term"]))
    for job in jobs:
        print(*fetch(job), flush=True)
    # First page per order, plus deeper pages in the largest groups.
    orders = page(
        ROOT / "skull" / "orders.json.gz",
        q="skull",
        institutionCode="usnm",
        limit=0,
        facet="orderKey",
        facetLimit=100,
    )
    for group in orders["facets"][0]["counts"]:
        order = group["name"]
        for offset in (0, 3000) if order == "1459" else (0,):
            if offset >= group["count"]:
                continue
            obj = page(
                ROOT / "skull" / "usnm" / f"{order}-{offset}.json.gz",
                q="skull",
                institutionCode="usnm",
                taxon_key=order,
                limit=300 if order == "1459" else 30,
                offset=offset,
            )
            print("USNM", order, offset, obj["count"], flush=True)


if __name__ == "__main__":
    main()
