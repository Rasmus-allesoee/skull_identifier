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
OWN, SCALE = 0.08, 0.03  # how much grown skulls of one species vary, and how far a scale may mislead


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
        return 10 * long / float(r["line"])
    if r["tick"] and int(r["lines"]) >= 6:
        return long / float(r["tick"])
    return None


def table():
    """One length for each skull if two of its sides agree within 6%, and one for each species. The rest is told apart by why it was left out."""
    from sizes import table as sizes

    skulls = defaultdict(dict)
    for r in csv.DictReader(open(STORE / "ruler.csv")):
        skulls[r["label"], r["record"]][r["side"]] = millimetres(r)
    known, *_ = sizes(sorted({k for k, _ in skulls}))
    why, lengths, each = Counter(), defaultdict(list), []
    for (label, record), sides in skulls.items():
        found = sorted(v for v in sides.values() if v)
        flat = [sides[s] for s in ("above", "below") if sides.get(s)]
        pairs = [(math.log(b / a), a, b) for a, b in zip(found, found[1:], strict=False)]
        if not found:
            why["no scale read"] += 1
            continue
        if not pairs or min(pairs)[0] > 0.06:
            why["one side only" if not pairs else "sides differ"] += 1
            continue
        _, a, b = min(pairs)
        # The view from the side often lacks the tip of the nose, so the flat views speak if they are part of the agreement
        good = [v for v in flat if a * 0.94 <= v <= b * 1.06] or [a, b]
        mm = float(np.mean(good))
        off = math.log(mm) - known[label][0] if label in known else 0.0
        # A period of five or ten millimetres, or of half a one, is far beyond what separates a skull from its kind
        if abs(off) > (0.45 if known.get(label, (0, 0, ""))[2] in ("E018", "literature", "judged") else 0.75):
            why["far from what is known"] += 1
            each.append((label, record, round(mm, 1), round(off, 2)))
            continue
        why["measured"] += 1
        lengths[label].append(mm)
    print(len(skulls), "skulls", dict(why))
    print("far off", sorted(each, key=lambda x: x[-1]))
    rows = []
    for k, some in sorted(lengths.items()):
        mm, n = float(np.exp(np.median(np.log(some)))), len(some)
        how = known.get(k, (0, 0, ""))[2]
        rows.append(dict(species=k, skulls=n, typical_mm=round(mm, 1), spread=round(math.sqrt(OWN**2 * (1 + 1 / n) + SCALE**2), 3),
                         before=round(math.exp(known[k][0]), 1) if k in known else "", source_before=how))  # fmt: skip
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
