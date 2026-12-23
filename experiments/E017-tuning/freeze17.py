"""Lock the unseen skulls before anything is trained. No encoder runs here.

freeze17.py [--write]. A row is one photograph, and all photographs of a skull and a finder stay together. Also
writes runs/E017/unseen.json, which keeps these finders and photographs out of everything that teaches.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from leads17 import OUT
from PIL import Image
from review17 import CROPS
from select17 import EXTRA, LATE, NEVER, VIEWS, earlier

from skullbench import sets
from skullbench.common import digest, orientations, rows
from skullbench.photos import index, read
from skullid.species import SPECIES

HERE = Path(__file__).resolve().parent
LISTED, STRANGERS = "tuning-confirmation-v1", "tuning-strangers-v1"
SMALLEST = 150  # pixels on the long side


def cut(place, box):
    import io

    with Image.open(io.BytesIO(read(place))) as im:
        im = im.convert("RGB")
    if box:
        four = json.loads(box)
        im = im.crop([int(v * s / 100) for v, s in zip(four, im.size * 2, strict=True)])
    return im


def close(crops, most=12):
    """Pairs that may show the same photograph, by reflected difference hash."""
    names = list(crops)
    hashes = {k: orientations(crops[k]) for k in names}
    found = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            gap = min((hashes[a][0] ^ h).bit_count() for h in hashes[b])
            if gap <= 40:
                found.append((gap, a, b))
    return sorted(found)[:most]


if __name__ == "__main__":
    people, photos = earlier()
    place = {r["id"]: r for r in json.loads((OUT / "candidates.json").read_text())}
    have, groups, seen = index(CROPS), defaultdict(list), set()
    judged = rows(HERE / "review.csv")
    for d in judged:
        r = place[d["id"]]
        side = (r["who"], r["record"], d["view"])
        if d["status"] != "keep" or side in seen:
            continue
        if r["created"] < LATE or r["who"] in people or r["id"] in photos:
            raise ValueError("Not fresh " + r["id"])
        crop = cut(have[f"crops/{r['id']}.jpg"], d["box"])
        if max(crop.size) < SMALLEST:
            print("too small", r["label"], r["id"], crop.size)
            continue
        seen.add(side)
        name = LISTED if r["label"] in SPECIES else STRANGERS
        groups[name].append((dict(r, view=d["view"], quality=d["quality"], box=d["box"]), crop))
    for name, mine in groups.items():
        skulls, crops, records = {}, {}, []
        for r, crop in sorted(mine, key=lambda x: (x[0]["label"], x[0]["who"], VIEWS.index(x[0]["view"]))):
            n = skulls.setdefault((r["who"], r["record"]), len(skulls) + 1)
            key = f"17-{'c' if name == LISTED else 's'}{n:04}{r['view'][0]}"
            row = {k: r[k] for k in ("label", "record", "photo", "view", "quality", "created", "grade", "europe", "rights", "box")}
            row |= dict(key=key, kind="field", source="iNaturalist", collection="iNaturalist", catalog=f"observer {r['who']}")
            row |= dict(url=f"https://www.inaturalist.org/photos/{r['id']}", pixels=digest(crop.tobytes()))
            row |= dict(taught=r["label"].split()[0] not in NEVER)
            records.append(row)
            crops[key] = crop
        print(name, len(records), "photographs", len(skulls), "skulls", Counter(r["view"] for r in records),
              Counter(r["quality"] for r in records), "never taught", sum(not r["taught"] for r in records))  # fmt: skip
        print("closest", close(crops))
        if name == LISTED:
            count = Counter((r["label"], r["view"]) for r in records)
            for k in (*SPECIES, *EXTRA):
                print(f"{k:28}", *(f"{v} {count[k, v]:3}" for v in VIEWS))
            print({v: sum(count[k, v] >= 10 for k in SPECIES) for v in VIEWS}, "species with ten or more")
        if "--write" in sys.argv:
            print(name, sets.save_photos(name, records, crops))
    if "--write" in sys.argv:
        labels = [r["id"] for r in rows(OUT / "upload/leads/labels.csv")]
        away = dict(
            # Everybody who was looked at, since two finders once posted the same fox.
            people=sorted({place[d["id"]]["who"] for d in judged}), photos=sorted(d["id"] for d in judged),
            earlier=sorted(people), reviewed=sorted(set(labels) | photos),
        )  # fmt: skip
        (OUT / "unseen.json").write_text(json.dumps(away))
        print({k: len(v) for k, v in away.items()})
