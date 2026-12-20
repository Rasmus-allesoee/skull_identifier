"""Find matched CC0 lateral and palatal candidate pairs in Naturalis Mammalia."""

import csv
import hashlib
import io
import json
import re
import subprocess
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from skullaudit.report import csvout, rights

ARCHIVE = "https://api.biodiversitydata.nl/v2/specimen/dwca/getDataSet/mammalia"


def archive_rows(path, stats):
    media = defaultdict(list)
    with zipfile.ZipFile(path) as z:

        def table(name):
            return csv.DictReader(io.TextIOWrapper(z.open(name + ".txt"), encoding="utf-8-sig"))

        for m in table("Multimedia"):
            stats["media"] += 1
            if m["license"] != "CC0 1.0":
                continue
            stats["cc0"] += 1
            media[m["CoreId"]].append(
                dict(
                    identifier=m["accessURI"],
                    description=m["caption"],
                    type=m["type"],
                    license="https://creativecommons.org/publicdomain/zero/1.0/",
                )
            )
        for r in table("Occurrence"):
            stats["occurrences"] += 1
            if r["id"] not in media:
                continue
            stats["with_cc0"] += 1
            if not r["preparations"].lower().startswith("skull"):
                continue
            stats["skull_with_cc0"] += 1
            if r["taxonRank"] not in ("species", "subspecies"):
                continue
            name = r["genus"] + " " + r["specificEpithet"]
            if not re.fullmatch("[A-Z][a-z]+ [a-z]+(?:-[a-z]+)?", name):
                continue
            yield dict(r, species=name, media=media[r["id"]])


def pair_candidates(records):
    labels = defaultdict(set)
    photos = defaultdict(lambda: defaultdict(set))
    owners = defaultdict(set)
    for r in records:
        code = r.get("catalogNumber", "").strip()
        name = r.get("species")
        if not code or not name:
            continue
        labels[code].add(name)
        if (
            r.get("genus") == "Homo"
            or name.startswith("Homo ")
            or r.get("identificationQualifier")
            or str(r.get("individualCount")) != "1"
        ):
            continue
        if not r.get("preparations", "").lower().startswith("skull"):
            continue
        for m in r.get("media", []):
            if m.get("type") != "StillImage" or rights(m.get("license", "")) != "cc0":
                continue
            stem, _, view = m.get("description", "").rpartition("_")
            url = m.get("identifier", "")
            if stem.casefold() != code.casefold() or view not in ("lat", "pal") or not url:
                continue
            photos[code][view].add(url)
            owners[url].add(code)
    for code, views in sorted(photos.items()):
        if len(labels[code]) != 1 or any(len(views[v]) != 1 for v in ("lat", "pal")):
            continue
        urls = [next(iter(views[v])) for v in ("lat", "pal")]
        if len(set(urls)) == 2 and all(len(owners[u]) == 1 for u in urls):
            yield code, next(iter(labels[code])), *urls


def download(name):
    path = Path("data/raw") / (("naturalis" if name == "mammalia" else name) + ".zip")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        tmp = path.with_suffix(".part")
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-filesize",
                "500000000",
                "--max-time",
                "240",
                ARCHIVE.rsplit("/", 1)[0] + "/" + name,
                "-o",
                str(tmp),
            ],
            check=True,
        )
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():
                raise ValueError("Invalid archive")
        tmp.replace(path)
    return path


def main():
    path = download("mammalia")
    stats = Counter()
    pairs = list(pair_candidates(archive_rows(path, stats)))
    counts = Counter(p[1] for p in pairs)
    out = Path("runs/audit")
    out.mkdir(exist_ok=True, parents=True)
    csvout(Path("runs/pairs.csv"), ["catalogNumber", "species", "lat", "pal"], pairs)
    csvout(
        out / "naturalis-species.csv",
        ["species", "paired_catalog_numbers"],
        counts.most_common(),
    )
    summary = dict(
        archive_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        archive_counts=stats,
        pairs=len(pairs),
        labels=len(counts),
        depth={n: sum(x >= n for x in counts.values()) for n in (2, 5, 10, 20, 30, 50, 100)},
        vouchers_at_depth={
            n: sum(x for x in counts.values() if x >= n) for n in (5, 10, 20, 30, 50)
        },
    )
    (out / "naturalis.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
