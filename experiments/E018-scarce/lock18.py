"""Everything kept by eye becomes locked sets or teachers. No encoder runs here.

lock18.py blind    crops under blind names for Kaggle, which describes them without a label
lock18.py [write]  the sets themselves, after near copies of teaching photographs were taken out
Portals whose finders are strangers to every earlier set give the finds. Museums and pages that never taught give the collections. The four
collections that taught before give more teachers. Mammals off the list from any of them test refusal.
"""

import io
import json
import re
import sys
from collections import Counter, defaultdict

from PIL import Image
from shortlist18 import OUT

from skullbench import sets
from skullbench.common import digest, orientations, rows
from skullbench.photos import index, read
from skullid.species import SPECIES

HERE = OUT.parent.parent / "experiments/E018-scarce"
FINDS, COLLECTIONS, STRANGERS, TEACHERS = "scarce-finds-v1", "scarce-collections-v1", "scarce-strangers-v1", "scarce-teachers-v1"
TAUGHT = ("Estonian Museum", "Cowan", "KUBI", "Porvoo")
PORTALS = ("Biofokus", "Species recordings from the Danish")  # also hold finds that were filed as specimens
SMALLEST = 150  # pixels on the long side
VIEWS = ("below", "above", "side")


def cut(place, box):
    with Image.open(io.BytesIO(read(place))) as im:
        im = im.convert("RGB")
    return im.crop([int(v * s / 100) for v, s in zip(json.loads(box), im.size * 2, strict=True)]) if box else im


def told(words, first, last):
    """One field of a page of the Russian portal."""
    found = re.search(first + r"\s+(.*?)\s+" + last, words)
    return found.group(1) if found else ""


def skull(r):
    """(finder, skull). Photographs that share both show one skull from several sides."""
    if r["source"] == "Mammals of Russia":
        w = r["words"]
        who = told(w, "Автор", "Место") or told(w, "Загрузил", "(?:Лицензия|$)")
        return "rusmam " + who, " ".join([r["label"], told(w, "Дата", "Неточная"), told(w, "Место", "Данные"), who])
    who = f"{r['source'][:12]} {r['who'] or r['record'] or r['id']}"
    return who, f"{r['source'][:12]} {r['record'] or r['id']}"


def kept():
    """Rows with their crop, in a fixed order."""
    crops = index(str(OUT / "crops-kept")) | index(str(OUT / "crops-more")) | index(str(OUT / "crops-own"))
    verdict = {r["id"]: r for r in rows(HERE / "crops-judged.csv")}
    for r in rows(OUT / "kept.csv"):
        v = verdict.get(r["id"])
        if v and v["verdict"] == "keep" and f"web/{r['id']}.jpg" in crops:
            view = v.get("view") or r["view"]
            yield r | dict(view=view, box=v["box"], quality="hard" if r["hard"] == "1" else "clear"), crops[f"web/{r['id']}.jpg"]


def strangers():
    crops = index(str(OUT / "crops-strangers"))
    verdict = {r["id"]: r["verdict"] for r in rows(HERE / "strangers-judged.csv")}
    for r in json.loads((OUT / "strangers.json").read_text()):
        if verdict[r["id"]] == "keep":
            row = dict(id=r["id"], label=r["label"], view=r["view"], source="iNaturalist", kind=r["kind"], record=r["record"], who=r["who"], date=r["created"], box="", quality="clear")
            yield row | dict(url=f"https://www.inaturalist.org/photos/{r['id']}"), crops[f"crops/{r['id']}.jpg"]


def place(r):
    """The set that a photograph belongs to."""
    if r["source"] == "iNaturalist":
        return STRANGERS
    if r["source"].startswith(TAUGHT):
        return TEACHERS
    if r["label"] not in SPECIES:
        return STRANGERS
    return FINDS if r["kind"] == "find" or r["source"].startswith(PORTALS) else COLLECTIONS


def taught():
    """(museum number, side) of the skulls that taught before."""
    return {(str(r.get("catalog")), r.get("view") or "below") for p in sets.ROOT.glob("*/records.json") for r in json.loads(p.read_text())}


def gathered():
    """{set: [(record, crop)]}. One photograph per skull and side, the first that is clear."""
    seen, out, old = set(), defaultdict(list), taught()
    away = {r["id"] for r in rows(HERE / "copies.csv")} if (HERE / "copies.csv").exists() else set()
    some = [*kept(), *strangers()]
    some.sort(key=lambda x: (x[0]["quality"] != "clear", x[0]["label"], x[0]["source"], x[0]["record"], x[0]["id"]))
    for r, at in some:
        who, one = (f"iNat {r['who']}", f"iNat {r['record']}") if r["source"] == "iNaturalist" else skull(r)
        if (one, r["view"]) in seen or r["id"] in away or (r.get("number"), r["view"]) in old:
            continue
        crop = cut(at, r["box"])
        if max(crop.size) < SMALLEST:
            print("too small", r["label"], r["source"], crop.size)
            continue
        seen.add((one, r["view"]))
        out[place(r)].append((r | dict(finder=digest(who)[:12], one=digest(one)[:12]), crop))
    return out


def close(crops, most=30):
    """Pairs that may show the same photograph."""
    names, found = list(crops), []
    hashes = {k: orientations(crops[k]) for k in names}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            gap = min((hashes[a][0] ^ h).bit_count() for h in hashes[b])
            if gap <= 44:
                found.append((gap, a, b))
    return sorted(found)[:most]


if __name__ == "__main__":
    mode, sheets = (sys.argv[1:] or ["look"])[0], gathered()
    if mode == "blind":
        import tarfile

        folder = OUT / "upload/fresh"
        folder.mkdir(parents=True, exist_ok=True)
        with tarfile.open(folder / "fresh.tar", "w") as tar:
            for some in sheets.values():
                for r, crop in some:
                    held = io.BytesIO()
                    crop.thumbnail((900, 900))
                    crop.save(held, "JPEG", quality=92)
                    info = tarfile.TarInfo(f"fresh/{digest(r['id'])[:16]}.jpg")
                    info.size = len(held.getvalue())
                    held.seek(0)
                    tar.addfile(info, held)
        print({k: len(v) for k, v in sheets.items()})
        raise SystemExit
    for name, some in sheets.items():
        skulls, crops, records = {}, {}, []
        for r, crop in sorted(some, key=lambda x: (x[0]["label"], x[0]["one"], VIEWS.index(x[0]["view"]))):
            n = skulls.setdefault(r["one"], len(skulls) + 1)
            key = f"18-{name.split('-')[1][0]}{n:04}{r['view'][0]}"
            row = {k: r[k] for k in ("label", "view", "quality", "source", "url", "date", "box", "finder")}
            row |= dict(key=key, kind=r["kind"], collection=r["source"], record=r["one"], id=r["id"], pixels=digest(crop.tobytes()))
            records.append(row)
            crops[key] = crop
        print(f"\n{name}: {len(records)} photographs, {len(skulls)} skulls, {len({r['finder'] for r in records})} finders", dict(Counter(r["view"] for r in records)))
        count = Counter((r["label"], r["view"]) for r in records)
        for k in SPECIES if name != STRANGERS else ():
            if any(count[k, v] for v in VIEWS):
                print(f"  {k:28}", *(f"{v} {count[k, v]:3}" for v in VIEWS), len({r["record"] for r in records if r["label"] == k}), "skulls")
        for gap, a, b in close(crops):
            who = {r["key"]: r for r in records}
            print("   close", gap, a, b, who[a]["label"], who[b]["label"], who[a]["source"][:20], who[b]["source"][:20])
        if mode == "write":
            print(name, sets.save_photos(name, records, crops))
