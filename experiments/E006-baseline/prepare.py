"""Rejoin the reviewed palatal candidates to the local Naturalis snapshot."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

from skullaudit.naturalis import archive_rows, pair_candidates

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E006")
ARCHIVE = Path("data/raw/naturalis.zip")
sys.path.insert(0, str(HERE.parent / "E005-jaws"))
from panel import locked, rows  # noqa: E402

sys.path.insert(0, str(HERE.parent / "E002-crops"))
from crop import crop  # noqa: E402


def digest(data):
    return hashlib.sha256(data).hexdigest()


def candidates():
    for n, field in [(2, "usable"), (3, "safe")]:
        manifest = {r["id"]: r for r in rows(Path(f"runs/E00{n}/manifest.csv"))}
        for r in rows(Path(f"results/E00{n}/views.csv")):
            if r["id"].endswith("p") and r.get("method", "warm") == "warm" and int(r[field]):
                m = manifest[r["id"]]
                yield str(n) + "-" + r["id"], m["catalog"], m["sha256"]
    for (c, _, sha), r in zip(
        locked(), rows(HERE.parent / "E005-jaws/reference.csv"), strict=True
    ):
        if r["status"] == "clean":
            yield "5-" + r["id"], c, sha


def prepare():
    if (
        digest(ARCHIVE.read_bytes())
        != "e57a206ee57deb77d3cc2c1ddc71c3674f345407cb6e4b182963038004f601c5"
    ):
        raise ValueError("Archive changed")
    records = list(archive_rows(ARCHIVE, Counter()))
    pairs = {c: (label, url) for c, label, _, url in pair_candidates(records)}
    prior = {r["catalogNumber"]: (r["species"], r["pal"]) for r in rows(Path("runs/pairs.csv"))}
    panel = list(candidates())
    counts = Counter(pairs[c][0] for _, c, _ in panel)
    entries = []
    for key, c, sha in panel:
        label, url = pairs[c]
        if counts[label] < 3:
            continue
        if prior[c] != pairs[c]:
            raise ValueError("Label or URL mismatch")
        (rec,) = [
            r
            for r in records
            if r["catalogNumber"] == c and any(m["identifier"] == url for m in r["media"])
        ]
        (media,) = [m for m in rec["media"] if m["identifier"] == url]
        path = Path("data/previews") / digest(url.encode())
        if digest(path.read_bytes()) != sha:
            raise ValueError("Source changed")
        with Image.open(path) as im:
            box = crop(im, True)
            patch = im.crop(box).convert("RGB")
        patch.save(OUT / (key + ".png"))
        entries.append(
            dict(
                key=key,
                catalog=c,
                label=label,
                collection=c.split(".")[0],
                sha=sha,
                box=box,
                pixels=digest(patch.tobytes()),
                media=media,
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
    return sorted(entries, key=lambda r: (r["label"], r["key"]))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    data = prepare()
    (OUT / "audit.json").write_text(json.dumps(data, indent=2))
    sheet = Image.new("RGB", (4 * 340, 9 * 230), "#444")
    for i, r in enumerate(data):
        print(
            r["key"],
            r["catalog"],
            r["record"]["scientificName"],
            r["record"]["otherCatalogNumbers"],
            r["record"]["recordNumber"],
            r["record"]["typeStatus"],
        )
        x, y = i % 4 * 340, i // 4 * 230
        with Image.open(OUT / (r["key"] + ".png")) as im:
            im.thumbnail((336, 206))
            sheet.paste(im, (x, y))
        ImageDraw.Draw(sheet).text((x, y + 207), r["key"] + " " + r["label"])
    sheet.save(OUT / "review.jpg", quality=96)
