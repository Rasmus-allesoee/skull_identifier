"""Finds of animals that no photograph ever taught, for the test of names that only scans and museums teach.

unknown.py gather FOLDER  photographs of bone records whose species the tool cannot name and a new source could teach, on numbered sheets
unknown.py lock FOLDER N... writes the chosen ones, by the numbers on the sheets, as runs/E019/upload/unseen/FOLDER.csv with its fingerprint
Records of an earlier folder stay out. The photographs come from iNaturalist's open archive, the records from GBIF.
"""

import csv
import hashlib
import io
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

from museums import number
from today import kept_as, species

HOME = Path("runs/E019")
ACROSS, DOWN, SIDE = 9, 6, 215


def names():
    """Every name that a new source could teach and the tool lacks."""
    read = lambda p: list(csv.DictReader(open(p)))  # noqa: E731
    world = {v for r in read("src/skullid/world.csv") for v in (r["name"], r["species"], species(r["species"]))}
    new = {r["label"] for p in ("scan-names.csv", "museum-names.csv") for r in read(f"results/E019/{p}") if r["label"] and not r["tool"]}
    for r in map(json.loads, open(HOME / "types" / "records.jsonl")):
        new.add(kept_as("USNM", number(r["catalogNumber"])) or species(r["species"] or ""))
    return new - world - {""}


def gather(folder):
    import requests
    from PIL import Image, ImageDraw

    here, wanted = HOME / folder, names()
    (here / "photos").mkdir(parents=True, exist_ok=True)
    had = {r["catalogNumber"] for p in HOME.glob("unseen*/records.json") if p.parent != here for r in json.loads(p.read_text())}
    records = [r | dict(label=species(r["species"] or "")) for r in map(json.loads, open(HOME / "place" / "bones.jsonl")) if r["catalogNumber"] not in had]
    records = [r for r in records if r["label"] in wanted and r["photos"]]
    (here / "records.json").write_text(json.dumps(records))
    print(len(wanted), "new names,", len(records), "records of", len({r["label"] for r in records}), "of them", flush=True)
    rows, web = [], requests.Session()
    for r in sorted(records, key=lambda r: (r["label"], r["catalogNumber"])):
        for u in r["photos"][:5]:
            found = re.search(r"photos/(\d+)/\w+\.(\w+)", u)
            if not found or "open-data" not in u:
                continue
            path = here / "photos" / f"{found[1]}.jpg"
            if not path.exists():
                got = web.get(f"https://inaturalist-open-data.s3.amazonaws.com/photos/{found[1]}/medium.{found[2]}", timeout=40)
                time.sleep(0.05)
                if got.status_code != 200:
                    continue
                path.write_bytes(got.content)
            rows.append(dict(id=found[1], ext=found[2], host="open", label=r["label"], record=r["catalogNumber"], lat=r["decimalLatitude"], lon=r["decimalLongitude"],
                             country=r["countryCode"]))  # fmt: skip
    (here / "rows.json").write_text(json.dumps(rows))
    size = ACROSS * DOWN
    for p in range(0, len(rows), size):
        page = Image.new("RGB", (ACROSS * SIDE, DOWN * (SIDE + 14)), "white")
        pen = ImageDraw.Draw(page)
        for i, r in enumerate(rows[p : p + size]):
            im = Image.open(io.BytesIO((here / "photos" / f"{r['id']}.jpg").read_bytes())).convert("RGB")
            im.thumbnail((SIDE - 4, SIDE - 4))
            x, y = i % ACROSS * SIDE, i // ACROSS * (SIDE + 14)
            page.paste(im, (x, y + 13))
            first = i + p == 0 or rows[i + p - 1]["record"] != r["record"]
            pen.text((x + 1, y), f"{p + i} {r['label'][:26]}{'' if first else ' +'}", fill="black" if first else "blue")
        page.save(here / f"sheet-{p // size}.jpg", quality=87)
    print(len(rows), "photographs on", (len(rows) - 1) // size + 1, "sheets")


def lock(folder, *numbers):
    rows = json.loads((HOME / folder / "rows.json").read_text())
    kept = [rows[int(n)] for n in numbers]
    path = HOME / "upload" / "unseen" / f"{folder}.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, list(kept[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(kept)
    seal = hashlib.sha256(path.read_bytes()).hexdigest()
    Path(f"datasets/unseen-names-v{folder.removeprefix('unseen')}.sha256").write_text(f"{seal}  {path}\n")
    print(len(kept), "photographs of", len({r["record"] for r in kept}), "records and", len({r["label"] for r in kept}), "species", seal[:12])
    print(Counter(r["label"] for r in kept).most_common(20))


if __name__ == "__main__":
    dict(gather=gather, lock=lock)[sys.argv[1]](*sys.argv[2:])
