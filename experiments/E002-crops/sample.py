"""Select one Naturalis pair per species and collection, reuse E001's local cache."""

import csv
import hashlib
import io
import subprocess
import time
from pathlib import Path

from PIL import Image

OUT = Path("runs/E002")
STRATA = {
    "bat": ["Myotis mystacinus", "Pipistrellus pipistrellus", "Plecotus auritus"],
    "rodent": ["Sciurus vulgaris", "Sundasciurus tenuis"],
    "mustelid": ["Martes foina", "Martes martes", "Mustela nivalis", "Mustela erminea"],
    "large": ["Vulpes vulpes", "Meles meles"],
}
EXTRA = {"RMNH": "Apodemus flavicollis", "ZMA": "Tamias sibiricus"}


def sample():
    with Path("runs/pairs.csv").open() as f:
        rows = list(csv.DictReader(f))
    for group, names in STRATA.items():
        for collection in EXTRA:
            for species in names + ([EXTRA[collection]] if group == "rodent" else []):
                pool = [
                    r
                    for r in rows
                    if r["species"] == species
                    and r["catalogNumber"].startswith(collection + ".")
                ]
                row = min(
                    pool,
                    key=lambda r: hashlib.sha256(
                        ("E002:" + r["catalogNumber"]).encode()
                    ).digest(),
                )
                yield group, collection, row


def images():
    for i, (group, collection, row) in enumerate(sample(), 1):
        for view in ("lat", "pal"):
            url = row[view]
            if not url.startswith("https://medialib.naturalis.nl/file/id/"):
                raise ValueError(url)
            path = Path("data/previews") / hashlib.sha256(url.encode()).hexdigest()
            yield f"{i:02}{view[0]}", group, collection, row, url, path


def fingerprint():
    """Bind the view numbers to the selected source IDs, URLs and image bytes."""
    digest = hashlib.sha256()
    for key, group, collection, row, url, path in images():
        raw = hashlib.sha256(path.read_bytes()).hexdigest()
        fields = [key, group, collection, row["species"], row["catalogNumber"], url, raw]
        digest.update(("\t".join(fields) + "\n").encode())
    return digest.hexdigest()


def verify():
    expected = Path(__file__).with_name("sample.sha256").read_text().strip()
    if fingerprint() != expected:
        raise ValueError("Source images changed. Do not reuse E002 annotations.")


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / "manifest.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "group", "collection", "species", "catalog", "url", "sha256"])
        for key, group, collection, row, url, path in images():
            if not path.exists():
                time.sleep(1)
                raw = subprocess.check_output(
                    [
                        "curl",
                        "-fsS",
                        "--retry",
                        "2",
                        "--max-time",
                        "40",
                        "--max-filesize",
                        "8000000",
                        url,
                    ]
                )
                with Image.open(io.BytesIO(raw)) as im:
                    im.verify()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            writer.writerow(
                [key, group, collection, row["species"], row["catalogNumber"], url, digest]
            )
            print(key, row["species"], flush=True)


if __name__ == "__main__":
    main()
