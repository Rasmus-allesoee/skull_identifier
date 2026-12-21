"""Recheck metadata and optionally fetch a fixed small palatal panel."""

import csv
import io
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

from skullaudit.naturalis import archive_rows, pair_candidates

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E007")
RESULTS = Path("results/E007")
CACHE = Path("data/previews")
sys.path.insert(0, str(HERE.parent / "E006-baseline"))
from panel6 import checked, digest, write  # noqa: E402

sys.path.insert(0, str(HERE.parent / "E002-crops"))
from crop import crop  # noqa: E402

QUOTA = {
    "Callosciurus notatus": (0, 4),
    "Martes foina": (2, 2),
    "Martes martes": (2, 3),
    "Mustela nivalis": (0, 2),
    "Myotis mystacinus": (2, 4),
    "Pipistrellus pipistrellus": (0, 2),
    "Plecotus auritus": (1, 3),
    "Sciurus vulgaris": (1, 0),
    "Sundasciurus tenuis": (2, 1),
    "Vulpes vulpes": (1, 2),
}


def rows(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def base(c):
    return c.removesuffix(".a").casefold()


def select(quotas_by_label=QUOTA, *, experiment=7, exclude=()):
    archive = Path("data/raw/naturalis.zip")
    if (
        digest(archive.read_bytes())
        != "e57a206ee57deb77d3cc2c1ddc71c3674f345407cb6e4b182963038004f601c5"
    ):
        raise ValueError("Snapshot changed")
    records = list(archive_rows(archive, Counter()))
    pairs = {c: (label, lat, pal) for c, label, lat, pal in pair_candidates(records)}
    idx = rows("runs/pairs.csv")
    if pairs != {r["catalogNumber"]: (r["species"], r["lat"], r["pal"]) for r in idx}:
        raise ValueError("Local index differs from archive")
    prior = set((HERE.parent / "E003-triage/prior.sha256").read_text().split())
    prior.update(
        digest(r["url"].encode()) for n in (2, 3) for r in rows(f"runs/E00{n}/manifest.csv")
    )
    prior.update((HERE.parent / "E005-jaws/urls.sha256").read_text().split())
    old = checked()
    used = {
        base(c)
        for c, (_, lat, pal) in pairs.items()
        if any(digest(url.encode()) in prior for url in (lat, pal))
    }
    used.update(base(r["catalog"]) for r in exclude)
    for r in old:
        c = r["catalog"]
        if (
            base(c) not in used
            or pairs[c][0] != r["label"]
            or pairs[c][2] != r["media"]["identifier"]
        ):
            raise ValueError("E006 linkage changed")
    selected = []
    depth = []
    for label, quotas in quotas_by_label.items():
        for src, q in zip(("RMNH", "ZMA"), quotas, strict=True):
            pool = [
                c
                for c, (name, _, _) in pairs.items()
                if name == label and c.startswith(src + ".")
            ]
            fresh = {}
            for c in sorted(pool, key=lambda k: digest((f"E{experiment:03}:" + k).encode())):
                if base(c) not in used:
                    fresh.setdefault(base(c), c)
            eligible = sum(r["label"] == label and r["collection"] == src for r in old)
            depth.append(
                dict(
                    label=label,
                    collection=src,
                    index=len(pool),
                    e006=eligible,
                    unseen_groups=len(fresh),
                    selected=q,
                )
            )
            chosen = list(fresh.values())[:q]
            if len(chosen) != q:
                raise ValueError("Not enough candidates")
            for c in chosen:
                url = pairs[c][2]
                (rec,) = [
                    r
                    for r in records
                    if r["catalogNumber"] == c
                    and any(m["identifier"] == url for m in r["media"])
                ]
                (m,) = [m for m in rec["media"] if m["identifier"] == url]
                if not (
                    rec["scientificName"].split()[:2] == label.split()
                    and rec["license"] == "CC0 1.0"
                    and rec["basisOfRecord"] == "PreservedSpecimen"
                    and m["description"].casefold() == (c + "_pal").casefold()
                    and url.startswith("https://medialib.naturalis.nl/file/id/")
                ):
                    raise ValueError("Verify source")
                selected.append(
                    dict(
                        key=f"{experiment}-{len(selected) + 1:02}",
                        label=label,
                        collection=src,
                        catalog=c,
                        media=m,
                        record={
                            k: rec[k]
                            for k in (
                                "occurrenceID",
                                "scientificName",
                                "identifiedBy",
                                "dateIdentified",
                                "otherCatalogNumbers",
                                "recordNumber",
                                "taxonRank",
                                "license",
                                "preparations",
                                "individualCount",
                                "basisOfRecord",
                                "typeStatus",
                            )
                        },
                    )
                )
    expected = sum(map(sum, quotas_by_label.values()))
    if len(selected) != expected or len({base(r["catalog"]) for r in selected}) != expected:
        raise ValueError("Unexpected panel")
    return selected, depth


def source(r):
    return CACHE / digest(r["media"]["identifier"].encode())


def acquire(panel, fetch, out=OUT):
    for i, r in enumerate(panel):
        path = source(r)
        if not path.exists():
            if not fetch:
                raise FileNotFoundError(path)
            time.sleep(1)
            raw = subprocess.check_output(
                [
                    "curl",
                    "-fsS",
                    "--max-filesize",
                    "8000000",
                    "--max-time",
                    "45",
                    r["media"]["identifier"],
                ]
            )
            with Image.open(io.BytesIO(raw)) as im:
                im.verify()
            path.write_bytes(raw)
        r["sha"] = digest(path.read_bytes())
        with Image.open(path) as im:
            box = crop(im, True)
            r["box"] = box
            if i % 8 == 0:
                sheet = Image.new("RGB", (4 * 400, 2 * 530), "#333")
            x, y = i % 4 * 400, i % 8 // 4 * 530
            sheet.paste(im.resize((398, 280)), (x, y))
            if box:
                patch = im.crop(box)
                patch.thumbnail((398, 220))
                sheet.paste(patch, (x, y + 282))
            ImageDraw.Draw(sheet).text(
                (x, y + 505), r["key"] + " " + r["label"] + " " + r["collection"]
            )
        if i % 8 == 7 or i == len(panel) - 1:
            sheet.save(out / f"sheet{i // 8}.jpg", quality=95)
        print(r["key"], path.stat().st_size, flush=True)
    (out / "audit.json").write_text(json.dumps(panel, indent=2))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    RESULTS.mkdir(exist_ok=True, parents=True)
    panel, depth = select()
    lock = digest(json.dumps(panel, sort_keys=True).encode())
    if sys.argv[1:] == ["--plan"]:
        print(lock)
        print("cached", sum(source(r).exists() for r in panel))
        write(RESULTS / "depth.csv", depth)
    elif lock == (HERE / "selection.sha256").read_text().strip():
        acquire(panel, sys.argv[1:] == ["--fetch"])
    else:
        raise ValueError("Panel changed")
