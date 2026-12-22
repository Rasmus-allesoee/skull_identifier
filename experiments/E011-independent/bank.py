"""Collapse the E006-E009 caches into one locked reference bank. Run once."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "E009-replication"))
sys.path.append(str(HERE.parent / "E008-background"))
sys.path.append(str(HERE.parent / "E007-depth"))
import score9  # noqa: E402
from freeze9 import prepare  # noqa: E402

from skullbench.bank import LOCK, PATH  # noqa: E402
from skullbench.common import digest, orientations  # noqa: E402

if __name__ == "__main__":
    train, queries, features = score9.load()
    _, bank, _, _, images, _ = prepare()
    images = bank | images
    records = []
    for r in train + queries:
        im = images[r["key"]]
        records.append(
            dict(
                key=r["key"],
                label=r["label"],
                collection=r["collection"],
                catalog=r["catalog"],
                url=r["media"]["identifier"],
                occurrence=r["record"]["occurrenceID"],
                file=r["sha"],
                pixels=digest(im.tobytes()),
                hashes=[f"{h:064x}" for h in orientations(im)],
                features={m: list(features[r["key"]][m]) for m in ("crop", "fusion")},
            )
        )
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(records, sort_keys=True))
    LOCK.write_text(f"{digest(PATH.read_bytes())}  {PATH}\n")
    print(len(records), "specimens", LOCK.read_text())
