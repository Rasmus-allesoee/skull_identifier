"""Museum skull leads that E011 skipped for their licences, through GBIF.

museum13.py [--fetch] [--thumbs]. Excludes Naturalis, the Smithsonian and London, whose
photographs of these species were either used before or show mostly ledgers and skins.
"""

import json
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

from find13 import RAW, THUMBS
from PIL import Image, ImageDraw

from skullbench.common import digest

API = "https://api.gbif.org/v1/occurrence/search"
KEYS = {
    "Martes foina": 5218887,
    "Martes martes": 5218878,
    "Mustela nivalis": 5218987,
    "Myotis mystacinus": 9754263,
    "Pipistrellus pipistrellus": 5218465,
    "Plecotus auritus": 5218507,
    "Sciurus vulgaris": 8211070,
}
SKIP = {"USNM", "NMNH", "NHMUK", "Naturalis Biodiversity Center"}
# Skins, mounts, barcoding vouchers and collections already opened in E011.
SKIP |= {"NTNU-VM", "MCNB", "NMBT", "LMM", "NHMO", "PRV", "ZFMK", "SKA", "NMR"}
SKIP |= {"Museum of Nature South Tyrol", "University of Oslo, Natural History Museum"}
SPECIMEN = dict(mediaType="StillImage", basisOfRecord=["PRESERVED_SPECIMEN", "MATERIAL_SAMPLE"])


def ask(**query):
    cmd = ["curl", "-fsS", "--compressed", "--max-time", "60"]
    return json.loads(subprocess.check_output([*cmd, API + "?" + urlencode(query, doseq=True)]))


def records(label):
    path = RAW / f"gbif-{label.replace(' ', '-').lower()}.json"
    if not path.exists():
        if "--fetch" not in sys.argv:
            raise FileNotFoundError(path)
        base = dict(SPECIMEN, taxonKey=KEYS[label])
        facet = ask(**base, limit=0, facet="institutionCode", facetLimit=60)
        names = [c["name"] for c in facet["facets"][0]["counts"]]
        names = [n for n in names if n not in {s.lower() for s in SKIP}]
        found = ask(**base, institutionCode=names, limit=300)
        if not found["endOfRecords"]:
            raise RuntimeError("More than one page")
        path.write_text(json.dumps(found["results"]))
    return [r for r in json.loads(path.read_text()) if r.get("institutionCode") not in SKIP]


def leads():
    for label in KEYS:
        for r in sorted(records(label), key=lambda r: r["key"]):
            for i, m in enumerate(r["media"]):
                if not m.get("identifier") or m.get("type") != "StillImage":
                    continue
                name = digest_md5(m["identifier"])
                cached = "https://api.gbif.org/v1/image/cache/200x/occurrence/"
                yield dict(
                    label=label,
                    source=r["institutionCode"],
                    record=str(r["key"]),
                    photo=i,
                    catalog=r.get("catalogNumber", ""),
                    created=r.get("eventDate", "")[:10],
                    grade="museum",
                    title=str(m.get("title") or m.get("description") or ""),
                    url=m["identifier"],
                    thumb=f"{cached}{r['key']}/media/{name}",
                    rights=(m.get("license") or "not stated").removeprefix(
                        "http://creativecommons.org/licenses/"
                    ),
                    credit=str(m.get("rightsHolder") or m.get("creator") or r["institutionCode"]),
                )


def digest_md5(text):
    import hashlib

    return hashlib.md5(text.encode()).hexdigest()


def thumb(r):
    return THUMBS / digest(r["thumb"])


def fetch(rows):
    failed = []
    for r in rows:
        if not thumb(r).exists():
            cmd = ["curl", "-fsSL", "--max-time", "20", "--max-filesize", "400000", r["thumb"]]
            got = subprocess.run(cmd, capture_output=True)
            if got.returncode or got.stdout[:1] == b"<":
                failed.append(r["source"])
            else:
                thumb(r).write_bytes(got.stdout)
            time.sleep(0.05)
    return failed


if __name__ == "__main__":
    rows = list(leads())
    print(len(rows), "photographs", len({r["record"] for r in rows}), "records")
    if "--thumbs" in sys.argv:
        with ThreadPoolExecutor(6) as pool:
            print("failed", Counter(sum(pool.map(fetch, (rows[i::6] for i in range(6))), [])))
    held = [r for r in rows if thumb(r).exists()]
    print(len(held), "thumbnails")
    side, columns, lines = 150, 14, 9
    out = Path("runs/E013/triage")
    out.mkdir(parents=True, exist_ok=True)
    held.sort(key=lambda r: (r["label"], r["source"], r["record"], r["photo"]))
    for n in range(0, len(held), columns * lines):
        sheet = Image.new("RGB", (columns * side, lines * (side + 24)), "#333")
        for i, r in enumerate(held[n : n + columns * lines]):
            x, y = i % columns * side, i // columns * (side + 24)
            try:
                with Image.open(thumb(r)) as im:
                    small = im.convert("RGB")
            except OSError:
                continue
            small.thumbnail((side - 4, side - 2))
            sheet.paste(small, (x, y))
            draw = ImageDraw.Draw(sheet)
            genus, species = r["label"].split()
            draw.text((x + 2, y + side), f"{genus[:3]} {species[:5]} {r['source'][:6]}", "yellow")
            draw.text((x + 2, y + side + 11), f"{r['record'][-6:]} p{r['photo']}")
        sheet.save(out / f"museum-{n // (columns * lines)}.jpg", quality=88)
