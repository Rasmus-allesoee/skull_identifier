"""Bring the museum photographs from Commons to this machine, two at a time.

fetch17.py writes runs/E017/upload/museum-photos/museum-N.tar and is resumed from what is already there. Commons
asks for its prepared sizes instead of originals, for a contact address and for at most 200 requests a minute. It turns
away the shared addresses of the training machine, so only the cropping runs there. The scarcest species come first, so that a run that is cut short still helps.
"""

import tarfile
import time
from collections import Counter
from pathlib import Path

from skullbench.common import digest, rows
from skullbench.photos import Shards, fetch
from skullid.species import SPECIES

OUT = Path("runs/E017/upload/museum-photos")
GAP = 0.5  # seconds between requests, a good half of what is allowed
LISTED = Path("runs/E017/upload/museum/museum-picks.csv")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    for path in OUT.glob("*.tar"):
        with tarfile.open(path) as tar:
            done |= {Path(m.name).stem for m in tar}
    name = {r["id"]: r["label"] for r in rows(LISTED.with_name("museum.csv"))}
    count = Counter(name.values())
    first = lambda r: (name[r["id"]] not in SPECIES, count[name[r["id"]]], digest(r["id"]))  # noqa: E731
    todo = sorted((r for r in rows(LISTED) if r["id"] not in done), key=first)
    start, lost = time.time(), 0
    out = Shards(OUT / f"museum-{len(list(OUT.glob('*.tar')))}")
    for n, (r, data) in enumerate(fetch(todo, None, threads=2, tries=5, gap=GAP), 1):
        if data is None:
            lost += 1
        else:
            out.add(f"photos/{r['id']}.jpg", data)
        if n % 250 == 0:
            print(n, "of", len(todo), lost, "lost", round(time.time() - start), "s", flush=True)
    out.close()
    print("done", len(todo) - lost, "lost", lost)
