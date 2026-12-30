"""How long is a type skull? Every photograph of the Smithsonian's type specimens shows a scale.

One kind has a line drawn into the black that is one centimetre long. The other has a ruler with a tick every millimetre along an edge or beside the skull.

ruler.py measure   reads the stored photographs in runs/E019/fetch-types and the crops, writes runs/E019/fetch-types/ruler.csv
ruler.py table     joins the sides of a skull, compares with what is known and writes results/E019/type-lengths.csv
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import io
import math
import sys
import tarfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

STORE, CROPS = Path("runs/E019/fetch-types"), Path("runs/E019/crops-types")
OUT = Path("results/E019/type-lengths.csv")


# Read by eye among the skulls far from what their weight and their kin say. The drawn line is half a centimetre on the first ones, and the others lack the nose or
# the back of the head, or are young.
HALF = {"USNM 164642", "USNM 181813", "USNM 251989", "USNM 310255", "USNM 361881", "USNM 361882", "USNM 370119"}
SHORT = {"USNM 18993", "USNM 53633", "USNM 175436", "USNM 391813"}


def drawn(g):
    """Pixels of the line that is one centimetre long, or None. It is thin, white all along and has black above and below."""
    white = g > 150
    best = None
    marks, _ = nd.label(white, np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]]))
    for ys, xs in nd.find_objects(marks):
        y, a, b = ys.start, xs.start, xs.stop
        if b - a < 60 or y < 12 or y > len(g) - 12 or a < 8 or b > g.shape[1] - 8:
            continue
        above, below = g[y - 9 : y - 5, a:b], g[y + 6 : y + 10, a:b]
        ends = max(g[y, a - 6 : a - 3].max(), g[y, b + 3 : b + 6].max())
        if np.percentile(above, 90) < 60 and np.median(below) < 60 and np.percentile(below, 60) < 60 and ends < 60 and (best is None or b - a > best):
            best = b - a
    return best


def beat(s):
    """Distance between even ticks along a line of pixels, and how even they are."""
    lit = nd.maximum_filter1d(s, 41) > 95
    marks, n = nd.label(lit)
    if not n:
        return None
    size = np.bincount(marks)[1:]
    if size.max() < 150:
        return None
    s = s[marks == size.argmax() + 1]
    s = s - nd.uniform_filter1d(s, 61)
    s = np.clip(s, -80, 80)
    n = len(s)
    f = np.fft.rfft(s, 2 * n)
    r = np.fft.irfft(f * np.conj(f))[:n] / np.maximum(np.arange(n, 0, -1), 1)
    if r[0] < 60:
        return None
    r = r / r[0]
    top = min(n // 3, 260)
    for lag in range(5, top):
        if r[lag] > 0.35 and r[lag] >= r[lag - 1] and r[lag] > r[lag + 1] and r[max(lag // 2, 1)] < 0.25:
            exact, many = float(lag), 1
            while (many + 1) * exact < 0.75 * n:  # each later beat tells the distance better
                at = int(round((many + 1) * exact))
                reach = max(int(0.25 * exact), 2)
                part = r[at - reach : at + reach + 1]
                if part.max() < 0.2:
                    break
                many += 1
                exact = (at - reach + int(part.argmax())) / many
            return (exact, float(r[lag]), many) if many >= 4 else None
    return None


def ticks(g):
    """Pixels of a millimetre on the ruler, how many lines of pixels agree and which way it lies."""
    best = None
    for way, a in (("upright", g.T), ("flat", g)):
        found = [b for i in range(2, len(a) - 2, 4) if (b := beat(a[i - 2 : i + 3].mean(0)))]
        if len(found) < 3:
            continue
        lag, even = np.array([b[0] for b in found]), np.array([b[1] for b in found])
        votes = [(even[np.abs(np.log(lag / v)) < 0.02].sum(), v) for v in lag]
        most = max(votes)[0]
        some = min(v for n, v in votes if n > 0.4 * most)  # beside the short ticks only the long ones are seen, every five or ten
        near = np.abs(np.log(lag / some)) < 0.02
        if near.sum() >= 3 and (best is None or even[near].sum() > best[3]):
            best = float(np.median(lag[near])), int(near.sum()), way, float(even[near].sum())
    return best and best[:3]


def extent(crop, width):
    """Length and height of the skull on its own black, in pixels of the stored photograph."""
    a = np.asarray(crop, np.int32)
    base = np.median(np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3)]), 0)
    solid = nd.binary_opening(np.abs(a - base).max(2) > 38, np.ones((3, 3)))
    marks, n = nd.label(nd.binary_dilation(solid, iterations=3))
    if not n:
        return None
    ys, xs = nd.find_objects(marks)[int(np.bincount(marks.ravel())[1:].argmax())]
    scale = width / crop.width
    return (xs.stop - xs.start - 6) * scale, (ys.stop - ys.start - 6) * scale


def measure(only=None):
    skulls = {r["name"].split("/")[-1].rsplit("-", 1)[0]: r for r in csv.DictReader(open("runs/E019/upload/types/skulls.csv"))}
    about = {r["id"]: r for r in csv.DictReader(open(CROPS / "crops.csv"))}
    rows, crops = [], tarfile.open(CROPS / "thumbs-0.tar")
    inside = {m.name.split("/")[-1]: m for m in crops.getmembers()}

    def one(job):
        k, data, crop = job
        g = np.asarray(Image.open(io.BytesIO(data)).convert("L"), np.float32)
        x0, y0, x1, y1 = map(int, about[k]["box"].split())
        size = extent(Image.open(io.BytesIO(crop)).convert("RGB"), x1 - x0)
        line = drawn(g)
        bare = g.copy()
        bare[y0:y1, x0:x1] = 0
        rule = ticks(bare)
        r = skulls[k]
        return dict(id=k, label=r["label"], record=r["record"], side=r["side"], long=size and round(size[0], 1), high=size and round(size[1], 1), line=line or "",
                    tick=rule and round(rule[0], 2) or "", lines=rule and rule[1] or "", way=rule and rule[2] or "", width=g.shape[1], height=g.shape[0])  # fmt: skip

    for path in sorted(STORE.glob("types-*.tar")):
        with tarfile.open(path) as tar, ThreadPoolExecutor(2) as pool:
            members = [m for m in tar if m.name.split("/")[-1].removesuffix(".jpg") in skulls]
            members = members[: int(only)] if only else members
            for start in range(0, len(members), 64):
                some = members[start : start + 64]
                jobs = [(m.name.split("/")[-1].removesuffix(".jpg"), tar.extractfile(m).read()) for m in some]
                jobs = [(k, d, crops.extractfile(inside[f"{k}-0.jpg"]).read()) for k, d in jobs]
                rows += pool.map(one, jobs)
            print(path.name, len(rows), "measured", flush=True)
    with open(STORE / "ruler.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def millimetres(r):
    """What a photograph says about the length. The drawn line is trusted most, a ruler if enough of it was seen."""
    long = float(r["long"] or 0)
    if not long:
        return None
    if r["line"]:
        return (5 if r.get("record") in HALF else 10) * long / float(r["line"])
    if r["tick"] and int(r["lines"]) >= 6:
        return long / float(r["tick"])
    return None


def agreed(sides):
    """One length for a skull if two of its sides agree within 6%, or why there is none."""
    found = sorted(v for v in sides.values() if v)
    if len(found) < 2:
        return "one side only" if found else "no scale read"
    gap, a, b = min((math.log(b / a), a, b) for a, b in zip(found, found[1:], strict=False))
    if gap > 0.06:
        return "sides differ"
    # The view from the side often lacks the tip of the nose, so the flat views speak if they are part of the agreement
    flat = [sides[s] for s in ("above", "below") if sides.get(s) and a * 0.94 <= sides[s] <= b * 1.06]
    return float(np.mean(flat or [a, b]))


def table():
    """One length for each species. A scale misread by a factor of two, five or ten is far from what the species or its kin should measure, so such skulls stay out.

    What the kin should measure is first guessed without these skulls and then with those that passed, since hardly any bat was known before.
    """
    from sizes import table as sizes

    skulls = defaultdict(dict)
    for r in csv.DictReader(open(STORE / "ruler.csv")):
        skulls[r["label"], r["record"]][r["side"]] = None if r["record"] in SHORT else millimetres(r)
    names, found = sorted({k for k, _ in skulls}), {k: agreed(v) for k, v in skulls.items()}
    before, *_ = sizes(names, {})
    measured, sure = {}, ("E018", "literature", "judged")
    for turn in range(3):
        known, *_ = sizes(names, measured)
        guess = {k: before[k] if before[k][2] in sure else known[k] for k in names if k in before}
        lengths, far = defaultdict(list), []
        for (label, record), mm in found.items():
            if isinstance(mm, str):
                continue
            how = guess.get(label, (0, 0, "relatives"))[2]
            off = math.log(mm) - guess[label][0] if label in guess else 0.0
            others = [math.log(v / mm) for (k, r), v in found.items() if k == label and r != record and not isinstance(v, str)]
            backed = sum(abs(v) < 0.12 for v in others) >= 2  # two more skulls of its kind say the same
            if abs(off) > (0.45 if how in sure else 0.53) and not (backed and abs(off) < 1.3):
                far.append((label, record, round(mm, 1), round(math.exp(guess[label][0]), 1), how))
            else:
                lengths[label].append(mm)
        measured = {k: (float(np.median(np.log(v))), len(v)) for k, v in lengths.items()}
        print("turn", turn, sum(map(len, lengths.values())), "skulls,", len(measured), "species,", len(far), "far off")
    print(len(skulls), "skulls", dict(Counter(v if isinstance(v, str) else "agree" for v in found.values())))
    print("far off", sorted(far))
    rows = [dict(species=k, skulls=n, typical_mm=round(math.exp(mm), 1), before=round(math.exp(before[k][0]), 1) if k in before else "",
                 source_before=before[k][2] if k in before else "") for k, (mm, n) in sorted(measured.items())]  # fmt: skip
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "species")
    for how in ("E018", "literature", "body mass", "relatives"):
        off = np.array([math.log(r["typical_mm"] / r["before"]) for r in rows if r["source_before"] == how])
        if len(off):
            print(how, len(off), "species, middle", round(float(np.median(off)), 3), "half within", round(float(np.median(np.abs(off))), 3), "spread", round(float(off.std()), 3))


if __name__ == "__main__":
    dict(measure=measure, table=table)[sys.argv[1]](*sys.argv[2:])
