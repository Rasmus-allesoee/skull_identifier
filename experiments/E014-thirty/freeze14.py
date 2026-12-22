"""Divide observers into two halves, then crop, mask and lock four sets. No encoder runs here.

freeze14.py [--write]. Decisions land in review.csv, so the division can be read without images.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import extra14
import finds14
import naturalis14
from boxes14 import full
from crop_finds14 import box_of, boxes, fixed
from leads14 import NEW, OUTSIDE
from naturalis14 import OUT, source
from views14 import LATE, seen_people

from skullbench import sets
from skullbench.common import digest, distances, orientations, rows, write
from skullbench.masks import Masker, binary

HERE = Path(__file__).resolve().parent
OLD = (
    "naturalis-palatal-images-v1",
    "independent-palatal-v1",
    "confirm-fox-squirrel-v1",
    "fresh-palatal-v1",
)
SETS = dict(
    reference="north-references-v1",
    confirmation="north-confirmation-v1",
    tuning="strangers-tuning-v1",
    strangers="strangers-confirmation-v1",
)
MOST = 8
# Strangers are divided by species. Each side has a close relative of a listed species.
TUNING = ("Procyon lotor", "Rattus rattus", "Capra hircus")
STRANGERS = ("Equus caballus", "Alces alces", "Muntiacus reevesi", "Myocastor coypus")

HOLD = {
    45: "only part of a palate",
    95: "face missing",
    96: "face missing",
    146: "narrow opening behind the palate, as in a rabbit",
    148: "narrow opening behind the palate, as in a rabbit",
    159: "seen from the front",
    195: "seen from the side",
    198: "blurred fragment",
    202: "seen from the front",
    283: "face missing",
    417: "seen from above",
    419: "fragment seen from the side",
}
HARD = """1 3 7 8 15 16 19 20 23 25 28 34 35 42 44 48 52 54 56 58 59 61 65 66 81 88 89 93 94 98
101 104 105 107 112 113 114 118 121 123 124 126 128 129 132 133 135 136 137 139 140 141 142 145
147 149 150 151 152 153 161 162 173 174 177 178 180 186 188 189 192 193 199 200 204 208 210 212
214 218 220 221 223 224 229 232 233 234 236 237 239 241 242 243 244 247 248 253 255 259 260 261
262 268 270 273 276 278 280 281 285 287 288 291 293 294 295 296 297 299 301 302 303 304 308 309
313 314 317 318 319 322 323 324 325 326 327 328 329 330 331 332 334 335 336 337 340 345 349 350
352 356 360 362 365 367 369 372 375 377 378 380 381 384 386 387 388 390 393 395 397 400 401 402
404 405 408 409 411 412 413 414 416 418 422 424 425 426 427 428 429 431 433 436 437 438 439 441
442 443"""
EXTRA_HOLD = {"14-t04": "one side of the skull is missing", "14-t11": "braincase missing"}
EXTRA_BOX = """m1 164 94 208 166|m2 164 94 208 166|m3 162 96 206 168|m4 158 90 206 168
m5 212 26 290 152|m6 178 32 232 122|m7 158 42 208 134|t01 48 106 132 158|t02 22 102 112 156
t03 102 260 188 318|t05 22 94 108 152|t06 36 94 122 150|t07 28 32 148 108|t08 30 32 136 98
t09 34 30 154 104|t10 30 32 168 110|t12 36 40 178 122"""


def extra_boxes():
    lines = [x.split() for row in EXTRA_BOX.splitlines() for x in row.split("|")]
    return {"14-" + n: list(map(int, box)) for n, *box in lines}


def divide(finds):
    """Give every observer one side. The rarest species choose first."""
    old, _ = seen_people()
    side = {f"observer {p}": "reference" for p in old}
    groups, half = defaultdict(list), {}
    for r in finds:
        groups[r["label"]].append(r)
    order = sorted(groups, key=lambda k: (k in OUTSIDE, len(groups[k]), k))
    for label in order:
        one = {}
        for r in sorted(groups[label], key=lambda r: digest("E014:" + r["record"])):
            if r["catalog"] in one:
                half[r["key"]] = "reserve"  # a second skull of the same species and observer
            else:
                one[r["catalog"]] = r
        pool = list(one.values())
        if label in TUNING or label in STRANGERS:
            want = "reference" if label in TUNING else "confirmation"
            name = "tuning" if label in TUNING else "strangers"
            fits = [r for r in pool if side.get(r["catalog"], want) == want]
            if want == "confirmation":
                fits = [r for r in fits if r["created"] >= LATE]
            for r in pool:
                half[r["key"]] = name if r in fits[:MOST] else "reserve"
            for r in fits[:MOST]:
                side[r["catalog"]] = want
            continue
        goal = min(MOST, -(-len(pool) // 2))
        count = Counter()
        # Skulls that can only go one way are placed first.
        def fate(r):
            known, early = side.get(r["catalog"]), r["created"] < LATE
            if known == "confirmation" and early:
                return "reserve"
            return known or ("reference" if early else None)

        for r in sorted(pool, key=lambda r: fate(r) is None):
            where = fate(r)
            if where == "reserve":
                half[r["key"]] = where
                continue
            if where is None:
                have = count["confirmation"]
                short = have < goal and (
                    have < 5 or have <= count["reference"] or label == "Vulpes vulpes"
                )
                where = "confirmation" if short else "reference"
                if where == "reference" and count["reference"] >= min(MOST, len(pool) - goal):
                    where = "confirmation"
            limit = MOST
            if label == "Vulpes vulpes" and where == "reference":
                limit = 0  # 84 fox finds already serve as references
            if count[where] >= limit:
                half[r["key"]] = "reserve"
                continue
            count[where] += 1
            side.setdefault(r["catalog"], where)
            half[r["key"]] = where
    return half


def reviewed():
    """Every photograph with its decision, and the crops that are kept."""
    table, records, crops = [], defaultdict(list), {}

    def add(r, half, box, im, quality):
        crop = im.crop(box)
        if max(crop.size) < 180:
            raise ValueError("Too few pixels " + r["key"])
        extra = dict(quality=quality, box=box, file=digest(source(r).read_bytes()))
        records[half].append(r | extra | dict(pixels=digest(crop.tobytes())))
        crops[r["key"]] = crop

    def note(r, status, half, quality="", box="", why=""):
        table.append(
            dict(key=r["key"], label=r["label"], status=status, half=half, quality=quality,
                 box=json.dumps(box) if box else "", note=why)
        )

    decided = {r["key"]: r for r in rows(OUT / "review-naturalis.csv")}
    for r in naturalis14.chosen():
        d = decided[r["key"]]
        if d["status"] == "hold":
            note(r, "hold", "", why=d["note"])
            continue
        box = json.loads(d["box"])
        add(r, "reference", box, full(r), "clear")
        note(r, "keep", "reference", "clear", box)
    by_hand = extra_boxes()
    for r in extra14.chosen():
        half = r.pop("half")
        if r["key"] in EXTRA_HOLD:
            note(r, "hold", "", why=EXTRA_HOLD[r["key"]])
            continue
        im = full(r)
        k = max(im.size) / 324
        box = [round(v * k) for v in by_hand[r["key"]]]
        r.setdefault("collection", r["source"])
        add(r, half, box, im, "clear")
        note(r, "keep", half, "clear", box)
    hard, finds = set(map(int, HARD.split())), finds14.chosen()
    held = {r["key"] for r in finds if int(r["key"][4:]) in HOLD}
    half = divide([r for r in finds if r["key"] not in held])
    suggested, by_hand = boxes(), fixed()
    for r in finds:
        n = int(r["key"][4:])
        if r["key"] in held:
            note(r, "hold", "", why=HOLD[n])
            continue
        im = full(r)
        box, quality = box_of(r, im, suggested, by_hand), "hard" if n in hard else "clear"
        if half[r["key"]] != "reserve":
            add(dict(r, collection="iNaturalist"), half[r["key"]], box, im, quality)
        note(r, "keep", half[r["key"]], quality, box)
    return table, records, crops


if __name__ == "__main__":
    table, records, crops = reviewed()
    print(Counter((r["status"], r["half"]) for r in table))
    counts = defaultdict(Counter)
    for half, items in records.items():
        for r in items:
            counts[r["label"]][half, r["kind"]] += 1
    for label in (*NEW, "Vulpes vulpes", *TUNING, *STRANGERS):
        print(f"{label:26}", {f"{h[:5]} {k[:6]}": n for (h, k), n in sorted(counts[label].items())})
    sides = defaultdict(set)
    for half, items in records.items():
        for r in items:
            if r["kind"] == "field":
                sides[r["catalog"]].add(half in ("reference", "tuning"))
    if any(len(v) > 1 for v in sides.values()):
        raise ValueError("An observer is on both sides")
    old, _ = seen_people()
    late = [r for h in ("confirmation", "strangers") for r in records[h] if r["kind"] == "field"]
    if any(r["created"] < LATE or int(r["catalog"].split()[-1]) in old for r in late):
        raise ValueError("Confirmation is not fresh")
    everything = [r for items in records.values() for r in items]
    if "--write" in sys.argv:
        write(HERE / "review.csv", table)
        known, old_crops = [], {}
        for name in OLD:
            found, images, _ = sets.load(name)
            known += found
            old_crops |= images
        for field in ("file", "pixels", "url", "key"):
            fresh = [r[field] for r in everything]
            if len(set(fresh)) != len(fresh) or set(fresh) & {r.get(field) for r in known}:
                raise ValueError("Duplicate " + field)
        hashes = {k: orientations(im) for k, im in (old_crops | crops).items()}
        pairs = distances(hashes, set(crops))[:40]
        write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
        print("closest", pairs[:8])
        masker = Masker()
        for half, name in SETS.items():
            mine = {r["key"]: crops[r["key"]] for r in records[half]}
            masks = {k: binary(masker(im)) for k, im in mine.items()}
            print(name, len(mine), sets.save(name, records[half], mine, masks))
