"""Side views of the Naturalis skulls that already lend a palate, and other views from small museums.

museum16.py fetch. Naturalis photographs the same animals from the side, so these need no new
specimens. The small museums were found in E013 and E014, and their records with several
photographs often show a scarce mustelid from every side. museum-picks.csv says which of those
photographs show what, museum-boxes.json where the cranium is and museum-held.json what stays out.
"""

import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from leads16 import OUT

from skullaudit import views
from skullaudit.naturalis import archive_rows
from skullbench import sets

FULL = Path("data/previews/e016-full")
THUMBS = Path("data/previews/e016-thumbs")
LISTED = OUT / "museum.json"
# Servers that refuse automated requests, and sources that only show skins or ledgers.
SKIP = {"CHAS", "MVZ", "MNHN", "USNM", "NMNH", "NHMUK", "AK", "LMM", "SMM", "CONCOL", "MSB"}
SKIP |= {"NHMO", "NTNU-VM", "NMR", "MSNF-SPE", "Naturalis Biodiversity Center"}
WANTED = ("mustela-nivalis", "mustela-erminea", "mustela-putorius", "martes-martes", "martes-foina")
WANTED += ("sciurus-vulgaris",)


def used():
    """Naturalis skulls of the reference sets, by catalogue number."""
    for s in ("naturalis-palatal-images-v1", "north-references-v1"):
        for r in sets.records_of(s):
            if r.get("kind", "naturalis") == "naturalis":
                yield r


def laterals():
    want = {r["catalog"]: r for r in used()}
    found = []
    for r in archive_rows(Path("data/raw/naturalis.zip"), Counter()):
        old = want.get(r["catalogNumber"])
        for m in r["media"] if old else ():
            if m["description"].lower().endswith("_lat"):
                row = dict(label=old["label"], kind="naturalis", source="Naturalis", rights="cc0")
                row |= dict(collection=old["collection"], catalog=old["catalog"], record=r["occurrenceID"])
                found.append(row | dict(photo=0, url=m["identifier"], seen="side"))
    return sorted(found, key=lambda r: r["catalog"])


def others():
    """Photographs of small museums with more than one picture per record."""
    for folder in ("e013", "e014"):
        for name in WANTED:
            path = Path(f"data/raw/{folder}/gbif-{name}.json")
            for r in json.loads(path.read_text()) if path.exists() else ():
                media = [m for m in r["media"] if m.get("identifier") and m.get("type") == "StillImage"]
                if r.get("institutionCode") in SKIP or len(media) < 2:
                    continue
                for i, m in enumerate(media):
                    tag = hashlib.md5(m["identifier"].encode()).hexdigest()
                    yield dict(
                        label=name.replace("-", " ").capitalize(),
                        kind="collection",
                        source=r.get("institutionCode", ""),
                        collection=r.get("institutionCode", ""),
                        record=str(r["key"]),
                        photo=i,
                        catalog=r.get("catalogNumber", ""),
                        country=r.get("country", ""),
                        url=m["identifier"],
                        thumb="https://api.gbif.org/v1/image/cache/200x/occurrence/"
                        f"{r['key']}/media/{tag}",
                        rights=(m.get("license") or "not stated").removeprefix(
                            "http://creativecommons.org/licenses/"
                        ),
                        credit=m.get("rightsHolder") or m.get("creator") or "",
                    )


def file(r):
    return FULL / views.name(r["url"])


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        rows, small = laterals(), list(others())
        print(len(rows), Counter(r["label"] for r in rows))
        print(len(small), Counter((r["label"], r["source"]) for r in small))
        LISTED.write_text(json.dumps(rows + small))
        print("thumbnails missing", views.fetch([r["thumb"] for r in small], THUMBS))
        FULL.mkdir(parents=True, exist_ok=True)
        for r in rows:
            if not file(r).exists():
                cmd = ["curl", "-fsSL", "--max-time", "60", "--max-filesize", "20000000", r["url"]]
                got = subprocess.run(cmd, capture_output=True)
                if got.returncode or got.stdout[:2] != b"\xff\xd8":
                    print("failed", r["catalog"], got.returncode, flush=True)
                else:
                    file(r).write_bytes(got.stdout)
                time.sleep(0.2)
        print("side views", sum(file(r).exists() for r in rows))
