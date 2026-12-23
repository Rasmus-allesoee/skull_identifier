"""Every reviewed photograph so far as one small archive for the training machine.

bank17.py writes runs/E017/upload/bank with bank.tar and bank.csv. Finders appear as a hash. The owner's
skulls are in none of these sets.
"""

import csv
import io
import json
import tarfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from skullbench import sets
from skullbench.common import digest
from skullbench.features import BANK
from skullbench.sides import fold, skull

OUT = Path("runs/E017/upload/bank")
LONG = 672  # pixels on the long side, so a close-up still fills 336
FIELDS = "set key label kind view fold who skull quality created grade record photo source".split()


def small(path):
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((LONG, LONG), Image.Resampling.LANCZOS)
        held = io.BytesIO()
        im.save(held, "JPEG", quality=93)
        return held.getvalue()


def every():
    """All records with the set they are in, oldest set first."""
    for lock in sorted(sets.LOCKS.glob("*.sha256")):
        name = lock.stem
        if not (sets.ROOT / name / "records.json").exists():
            continue
        records, crops, _ = sets.load(name)
        for r in records:
            r.setdefault("view", "below")
            r = r | dict(set=name, kind="naturalis" if name == BANK else r["kind"])
            r |= dict(fold=fold(r), skull=digest(skull(r))[:12], who=digest(str(r["catalog"]))[:12])
            yield r, crops.paths[r["key"]]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    found = list(every())
    with ProcessPoolExecutor(3) as pool, tarfile.open(OUT / "bank.tar", "w") as tar:
        for (r, _), data in zip(found, pool.map(small, [p for _, p in found], chunksize=20), strict=True):
            info = tarfile.TarInfo(f"{r['set']}/{r['key']}.jpg")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    with (OUT / "bank.csv").open("w") as f:
        out = csv.DictWriter(f, FIELDS, extrasaction="ignore", lineterminator="\n")
        out.writeheader()
        out.writerows(r for r, _ in found)
    owner = {str(r.get("source")) for r, _ in found}
    print(len(found), "photographs", (OUT / "bank.tar").stat().st_size // 10**6, "MB", json.dumps(sorted(owner)))
