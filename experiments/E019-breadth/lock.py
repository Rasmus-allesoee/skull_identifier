"""Lock the finds of people whom no model ever saw as the unseen test of E019. Judged by eye on 28 December 2026 before any of them was described.

lock.py. Reads the drawn candidates and the small copies that kaggle/looks.py packed, leaves out what shows no cranium and writes the set world-finds-v1.
Nobody in it may teach, with any photograph.
"""

import csv
import io
import json
import tarfile
from collections import Counter
from pathlib import Path

from PIL import Image

from skullbench import sets
from skullbench.common import digest

NAME, CAP = "world-finds-v1", 40
# Numbers on the sheets. A hand, a leaf, a pen, a pelvis, a single tooth, a lower jaw alone or something nobody can call a skull.
NOT = """19 59 80 94 104 120 158 160 176 180 187 192 203 212 214 223 226 231 239 241 243 260 262 263 277 285 286 290 291 294 310 311 312 314 319 320 321 327 331 337 342 353 363
380 381 382 398 401 412 413 415 419 424 439 451 452 465 467 469 476 488 497"""


def drawn():
    """One photograph per finder and species in the order of a hash, at most forty per species, then sorted by how many there are."""
    rows = {r["name"]: r for r in csv.DictReader(open("runs/E019/upload/more/more.csv"))}
    seen, count, out = set(), Counter(), []
    for r in sorted(
        (r for r in rows.values() if r["fresh"] == "1"), key=lambda r: digest("19" + r["name"])
    ):
        key = r["who"], r["label"]
        if key not in seen and count[r["label"]] < CAP:
            seen.add(key)
            count[r["label"]] += 1
            out.append(r)
    return sorted(out, key=lambda r: (-count[r["label"]], r["label"]))


if __name__ == "__main__":
    bad, some = {int(v) for v in NOT.split()}, drawn()
    leads = {str(r["id"]): r for r in map(json.loads, open("runs/E017/leads.jsonl"))}
    records, images = [], {}
    with tarfile.open("runs/E019/looks/looks-0.tar") as tar:
        for i, r in enumerate(some, 1):
            if i in bad:
                continue
            photo = Path(r["name"]).stem
            key = f"19-w{len(records) + 1:04}{r['view'][0]}"
            images[key] = Image.open(io.BytesIO(tar.extractfile(r["name"]).read())).convert(
                "RGB"
            )
            records.append(
                dict(key=key, label=r["label"], view=r["view"], quality="", source="iNaturalist", kind="find", url=f"https://www.inaturalist.org/photos/{photo}", id=photo, name=r["name"],
                     record=r["record"], finder=r["who"], date=leads[photo]["created"], place=leads[photo]["where"], pixels=digest(images[key].tobytes()))
            )  # fmt: skip
    print(
        len(some),
        "drawn,",
        len(bad),
        "left out,",
        len(records),
        "locked",
        sets.save_photos(NAME, records, images),
    )
    print(
        len({r["label"] for r in records}),
        "species",
        Counter(r["label"] for r in records).most_common(12),
        Counter(r["view"] for r in records),
    )
