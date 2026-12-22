"""Museum leads for stoat and polecat, which finders almost never photograph.

museum14.py [--fetch] [--thumbs]. GBIF metadata, small previews from GBIF's own cache.
"""

import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image, ImageDraw

from skullbench.common import digest

RAW = Path("data/raw/e014")
THUMBS = Path("data/previews/e014-thumbs")
OUT = Path("runs/E014")
API = "https://api.gbif.org/v1/occurrence/search"
KEYS = {"Mustela erminea": 5219019, "Mustela putorius": 5218911}
# Naturalis is used directly. The Smithsonian and London show ledgers and skins.
# Chicago refuses automated requests, so it stays out.
SKIP = {"usnm", "nmnh", "nhmuk", "chas", "naturalis biodiversity center"}
LIMIT = 40  # records per museum, in key order


def ask(**query):
    cmd = ["curl", "-fsS", "--compressed", "--max-time", "60"]
    return json.loads(subprocess.check_output([*cmd, API + "?" + urlencode(query, doseq=True)]))


def records(label, fetch):
    path = RAW / f"gbif-{label.replace(' ', '-').lower()}.json"
    if not path.exists():
        if not fetch:
            raise FileNotFoundError(path)
        base = dict(
            taxonKey=KEYS[label],
            mediaType="StillImage",
            basisOfRecord=["PRESERVED_SPECIMEN", "MATERIAL_SAMPLE"],
        )
        facet = ask(**base, limit=0, facet="institutionCode", facetLimit=60)
        names = [c["name"] for c in facet["facets"][0]["counts"] if c["name"] not in SKIP]
        found = []
        for name in names:
            found += ask(**base, institutionCode=name, limit=LIMIT)["results"]
            time.sleep(0.3)
        path.write_text(json.dumps(found))
    return json.loads(path.read_text())


def leads(fetch=False):
    for label in KEYS:
        for r in sorted(records(label, fetch), key=lambda r: (r.get("institutionCode", ""), r["key"])):
            for i, m in enumerate(r["media"]):
                if not m.get("identifier") or m.get("type") != "StillImage":
                    continue
                name = hashlib.md5(m["identifier"].encode()).hexdigest()
                yield dict(
                    label=label,
                    kind="collection",
                    source=r.get("institutionCode", ""),
                    record=str(r["key"]),
                    photo=i,
                    catalog=r.get("catalogNumber", ""),
                    created=r.get("eventDate", "")[:10],
                    grade="museum",
                    country=r.get("country", ""),
                    url=m["identifier"],
                    thumb="https://api.gbif.org/v1/image/cache/200x/occurrence/"
                    f"{r['key']}/media/{name}",
                    rights=(m.get("license") or "not stated").removeprefix(
                        "http://creativecommons.org/licenses/"
                    ),
                    credit=m.get("rightsHolder") or m.get("creator") or "",
                )


def thumb(r):
    return THUMBS / digest(r["thumb"])


if __name__ == "__main__":
    rows = list(leads("--fetch" in sys.argv))
    print(len(rows), Counter((r["label"][8:], r["source"]) for r in rows).most_common(50))
    if "--thumbs" in sys.argv:
        todo = [r for r in rows if not thumb(r).exists()]
        jobs = []
        for n in range(4):
            cmd = ["curl", "-sSL", "--fail", "--max-time", "150"]
            for r in todo[n::4]:
                cmd += [r["thumb"], "-o", str(thumb(r))]
            jobs.append(subprocess.Popen(cmd, stderr=subprocess.DEVNULL))
        [j.wait() for j in jobs]
        held = [r for r in rows if thumb(r).exists()]
        print(len(held), "previews")
        columns, side = 14, 140
        for n in range(0, len(held), columns * 9):
            sheet = Image.new("RGB", (columns * side, 9 * (side + 12)), "#333")
            for i, r in enumerate(held[n : n + columns * 9]):
                try:
                    with Image.open(thumb(r)) as im:
                        im = im.convert("RGB")
                except OSError:
                    continue
                im.thumbnail((side - 3, side - 3))
                x, y = i % columns * side, i // columns * (side + 12)
                sheet.paste(im, (x, y))
                text = f"{r['label'][8:10]} {r['source'][:5]} {r['record'][-5:]}:{r['photo']}"
                ImageDraw.Draw(sheet).text((x, y + side - 1), text, "yellow")
            sheet.save(OUT / f"museum-{n // (columns * 9)}.jpg", quality=85)
