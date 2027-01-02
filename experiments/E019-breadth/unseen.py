"""Open a locked set of world finds once, with the tool as it stands.

unseen.py see SET MODEL [MOST]     looks at every crop with the shipped code and keeps the vectors in runs/E019/exam. Needs .local/torch, and goes on where it stopped
unseen.py score SET OUT MODEL...   names them without a place, with only the country, and at the exact place with a table that knows nothing their finders recorded, see pack.py apart
SET is world-finds-v1 (437 finds of 143 species, opened on 28 December), world-finds-v2, or unseen-names: 188 records of 119 species that no find ever taught, some with several
photographs, and a photograph has two crops where the two outlines disagree, which the tool would look at both. MODEL is a file in runs/models without its ending. Run with PYTHONPATH=src
"""

import csv
import hashlib
import io
import json
import re
import sys
import tarfile
import time
from collections import Counter
from contextlib import nullcontext
from pathlib import Path

import numpy as np
from confirm import kin
from pack import APART
from PIL import Image
from place import HOME, OUT

from skullbench import sets
from skullid.identify import answer, load
from skullid.place import Places
from skullid.species import SPECIES, world

MODELS = Path("runs/models")


def countries(records):
    """The country GBIF gives for a record, or for the nearest bone record when it does not list this one."""
    bones = [json.loads(line) for line in open(HOME / "bones.jsonl")]
    bones = [r for r in bones if r["countryCode"] and r["decimalLatitude"] is not None]
    known = {r["catalogNumber"]: r["countryCode"] for r in bones}
    at = np.radians([[r["decimalLatitude"], r["decimalLongitude"]] for r in bones])
    out = {}
    for r in records:
        if str(r["record"]) in known:
            out[r["key"]] = known[str(r["record"])]
            continue
        if not r["place"]:  # its finder keeps the place hidden
            continue
        a, o = np.radians(r["place"])
        near = np.sin(a) * np.sin(at[:, 0]) + np.cos(a) * np.cos(at[:, 0]) * np.cos(
            at[:, 1] - o
        )
        out[r["key"]] = bones[int(near.argmax())]["countryCode"]
    return out


def locked(name):
    """The records of a set and its crops. A record lists its crops, and the photograph each belongs to."""
    if name != "unseen-names":
        records, crops, _ = sets.load(name)
        return [r | dict(crops=[r["key"]], photo=[0]) for r in records], lambda k: crops[k].convert("RGB")
    found, files = {}, {}
    for seal in sorted(Path("datasets").glob("unseen-names-v*.sha256")):
        sha, path = seal.read_text().split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha:
            raise ValueError(f"{path} is not what was locked")
        pack = tarfile.open(HOME.parent / f"cut-{Path(path).stem}" / "cut-0.tar")
        for m in pack.getnames():
            if m.endswith(".jpg"):
                files.setdefault(re.search(r"-(\d+)\.jpg$", m)[1], []).append((pack, m))
        for r in csv.DictReader(open(path)):
            new = dict(key=r["record"], label=r["label"], record=r["record"], view="", place=[float(r["lat"]), float(r["lon"])], country=r["country"], crops=[], photo=[])
            mine = found.setdefault(r["record"], new)
            n = len(set(mine["photo"]))
            for _, m in sorted(files[r["id"]], key=lambda f: f[1]):
                mine["crops"].append(m)
                mine["photo"].append(n)
    where = {m: pack for some in files.values() for pack, m in some}
    return list(found.values()), lambda k: Image.open(io.BytesIO(where[k].extractfile(k).read())).convert("RGB")


def kept(name, model):
    return Path("runs/E019/exam") / f"{model}-{name}.npz"


def see(name, model, most=None):
    from skullid.identify import Identifier

    records, crop = locked(name)
    path, tool, start = kept(name, model), Identifier(MODELS / f"{model}.npz"), time.time()
    path.parent.mkdir(parents=True, exist_ok=True)
    with np.load(path) if path.exists() else nullcontext({}) as z:
        had = {k: z[k] for k in z}
    todo = [k for r in records for k in r["crops"] if k not in had][: most and int(most)]
    for n, k in enumerate(todo, 1):
        had[k] = tool.vector(crop(k))
        if n % 50 == 0 or n == len(todo):
            np.savez(path, **had)
            left = (time.time() - start) / n * (len(todo) - n)
            print(n, "of", len(todo), "done about", time.strftime("%H:%M", time.localtime(time.time() + left)), flush=True)


def named(model, records, x, lands, places):
    (fitted, settings), rows = load(model), []
    for r, v in zip(records, x, strict=True):
        truth = world()[r["label"]][0] if r["label"] in world() else r["label"]
        land = lands.get(r["key"])
        spots = dict(
            country=places.find(land) if land else None,
            exact=places.at(*r["place"]) if r["place"] else None,
        )
        row = dict(
            photograph=r["key"],
            truth=truth,
            view=r["view"],
            northern=int(r["label"] in SPECIES),
            land=land or "",
        )
        found = answer(fitted, settings, v, photo=r["photo"])
        row["none"] = found.species[0][0]
        for how, spot in spots.items():
            if spot is None:
                continue
            found = answer(fitted, settings, v, spot=spot, photo=r["photo"])
            rank, said, share = found.sure_of
            right = dict(
                species=said == truth,
                genus=said == truth.split()[0],
                family=said == kin(r["label"]),
            ).get(rank, False)
            row |= {
                how: found.species[0][0],
                f"{how}_three": int(truth in [k for k, _ in found.species[:3]]),
                f"{how}_says": rank,
                f"{how}_said": said or "",
                f"{how}_right": int(right),
                f"{how}_share": round(share, 3),
            }
        rows.append(row)
    return rows


def score(name, to, *models):
    (records, _), places, out = locked(name), Places(APART), []
    lands = {r["key"]: r["country"] for r in records} if name == "unseen-names" else countries(records)
    for model in models:
        with np.load(kept(name, model)) as z:
            x = {k: z[k] for k in z}
        some = [r for r in records if all(k in x for k in r["crops"])]
        if len(some) < len(records):
            print("only", len(some), "of", len(records), "were looked at")
        rows = named(MODELS / f"{model}.npz", some, [np.stack([x[k] for k in r["crops"]]) for r in some], lands, places)
        out += [dict(model=model, **r) for r in rows]
        print(
            "\n" + model,
            len(rows),
            "finds, right without a place",
            sum(r["none"] == r["truth"] for r in rows),
        )
        for how in ("country", "exact"):
            some = [r for r in rows if how in r]
            spoken = [r for r in some if r[f"{how}_says"] != "unsure"]
            print(
                f"{how}: first {sum(r[how] == r['truth'] for r in some)} of {len(some)}, among three {sum(r[f'{how}_three'] for r in some)},",
                f"speaks {len(spoken)}, right {sum(r[f'{how}_right'] for r in spoken)} = {np.mean([r[f'{how}_right'] for r in spoken]):.3f}",
                {k: (n, sum(r[f"{how}_right"] for r in some if r[f"{how}_says"] == k)) for k, n in Counter(r[f"{how}_says"] for r in some).items()},
            )  # fmt: skip
    with open(OUT / f"{to}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(max(out, key=len)), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    dict(see=see, score=score)[sys.argv[1]](*sys.argv[2:])
