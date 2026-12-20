"""Lock a small metadata panel before acquisition, then render blinded crops locally."""

import csv
import hashlib
import io
import subprocess
import sys
import time
from pathlib import Path

from gate import accept, features, flags
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E003")
CACHE = Path("data/previews")
SPECIES = [
    "Myotis mystacinus",
    "Pipistrellus pipistrellus",
    "Plecotus auritus",
    "Sciurus vulgaris",
    "Sundasciurus tenuis",
    "Martes foina",
    "Martes martes",
    "Mustela nivalis",
    "Vulpes vulpes",
    "Meles meles",
]


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def select():
    with Path("runs/pairs.csv").open() as f:
        rows = list(csv.DictReader(f))
    excluded = set((HERE / "prior.sha256").read_text().split())
    used = set()
    for i, name in enumerate(SPECIES):
        for j, source in enumerate(["RMNH", "ZMA"]):
            pool = [
                r
                for r in rows
                if r["species"] == name
                and r["catalogNumber"].startswith(source + ".")
                and not any(digest(r[v]) in excluded for v in ("lat", "pal"))
            ]
            row = min(pool, key=lambda r: digest("E003:" + r["catalogNumber"]))
            for view in ("lat", "pal"):
                url = row[view]
                if not url.startswith("https://medialib.naturalis.nl/file/id/") or url in used:
                    raise ValueError("Unexpected or duplicate URL")
                used.add(url)
                yield f"{2 * i + j + 1:02}{view[0]}", source, row["catalogNumber"], url


def fingerprint():
    return digest(repr(list(select())))


def run():
    from importlib.util import module_from_spec, spec_from_file_location

    spec = spec_from_file_location("e002", HERE.parent / "E002-crops/crop.py")
    baseline = module_from_spec(spec)
    spec.loader.exec_module(baseline)
    if fingerprint() != (HERE / "selection.sha256").read_text().strip():
        raise ValueError("Panel changed")
    OUT.mkdir(exist_ok=True, parents=True)
    CACHE.mkdir(exist_ok=True, parents=True)
    seen = set()
    with (OUT / "manifest.csv").open("w") as f, (OUT / "rules.csv").open("w") as g:
        rawlog = csv.writer(f)
        rawlog.writerow(["id", "catalog", "url", "sha256", "box"])
        log = csv.writer(g, lineterminator="\n")
        log.writerow(["id", "collection", "flags", "pixel", "conservative"])
        for i, (key, source, catalog, url) in enumerate(select()):
            path = CACHE / digest(url)
            if not path.exists():
                time.sleep(1)
                raw = subprocess.check_output(
                    [
                        "curl",
                        "-fsS",
                        "--max-filesize",
                        "8000000",
                        "--max-time",
                        "40",
                        "--retry",
                        "2",
                        url,
                    ]
                )
                with Image.open(io.BytesIO(raw)) as im:
                    im.verify()
                path.write_bytes(raw)
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if sha in seen:
                raise ValueError("Duplicate photo")
            seen.add(sha)
            if i % 8 == 0:
                proposals = Image.new("RGB", (1200, 4 * 315), "#252525")
                originals = proposals.copy()
            x, y = i % 2 * 600, (i % 8) // 2 * 315
            with Image.open(path) as im:
                box = baseline.crop(im, True)
                rawlog.writerow([key, catalog, url, sha, box])
                values = None
                if box:
                    patch = im.crop(box)
                    values = features(patch)
                    patch.save(OUT / (key + ".png"))
                    patch.thumbnail((594, 290))
                    proposals.paste(patch, (x, y + 20))
                else:
                    (OUT / (key + ".png")).unlink(missing_ok=True)
                im.thumbnail((594, 290))
                originals.paste(im, (x, y + 20))
            for sheet in (proposals, originals):
                ImageDraw.Draw(sheet).text((x + 4, y + 2), key, fill="white")
            log.writerow(
                [
                    key,
                    source,
                    "|".join(flags(values)),
                    int(not flags(values)),
                    int(accept(key[-1], values)),
                ]
            )
            if i % 8 == 7:
                proposals.save(OUT / f"proposals{i // 8}.png")
                originals.save(OUT / f"sources{i // 8}.png")
            print(key, flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fingerprint"]:
        print(fingerprint())
    else:
        run()
