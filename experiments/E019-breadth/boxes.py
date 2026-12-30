"""Which box around the skull lets the pair name whole photographs best? Reads what kaggle/boxes.py stored.

boxes.py score    names every find with each box, chooses on half of the finders and tells what the other half says, writes results/E019/boxes.csv
boxes.py sheet    draws 96 photographs where the two boxes differ most from each other, today's in red and the new one in green
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import io
import json
import sys
import tarfile
from pathlib import Path

import numpy as np

from skullbench.ground import usable
from skullid.crop import overlap
from skullid.species import SPECIES
from skullid.worlds import added

HOME, FEW, SHARP = Path("runs/E019/boxes"), 20, 16.0
RUNS = ("free-a", "grey")
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731


def layer(run, x):
    """One score per name, all sides of a species added up, as in skullbench.wide."""
    with np.load(f"runs/E019/layer-{run}/half-{run}-layer.npz") as z:
        names, sharp = z["names"].astype(str), float(z["blend"])
        z = {k: z[k].astype(np.float32) for k in ("centre", "matrix", "directions", "offsets")}
    s = unit((unit(x) - z["centre"]) @ z["matrix"]) @ z["directions"].T + z["offsets"]
    listed = np.unique(names)
    return listed, np.stack([added(s[:, names == k], sharp) for k in listed], 1)


def joined(finds, names):
    """The scores of both eyes in one, the colour half silent about names with few finds."""
    depth = json.loads(Path("runs/E019/layer-grey/half-grey-finds.json").read_text())
    few = np.array([depth.get(k, 0) < FEW for k in names])
    a, b = finds["free-a"], finds["grey"]
    shift = b[:, ~few].max(1) - a[:, ~few].max(1)
    return np.where(few, b, (a + shift[:, None] + b) / 2) * SHARP


def told():
    made = list(csv.DictReader(open(HOME / "boxes-found.csv")))
    finds = {}
    for run in RUNS:
        x = sum(np.load(HOME / f"{run}-{w}.npy").astype(np.float32) for w in ("photo", "alone"))
        names, finds[run] = layer(run, unit(x))
    return made, names, joined(finds, names)


def score():
    made, names, s = told()
    about = {r["id"]: r for r in csv.DictReader(open("runs/E019/upload/boxes/boxes.csv"))}
    who = {r["name"][6:-4]: r["who"] for r in csv.DictReader(open("runs/E019/upload/more/more.csv"))}  # fmt: skip
    at = {(r["id"], r["way"]): i for i, r in enumerate(made)}
    ids = sorted({r["id"] for r in made})
    old, new = (np.array([at[k, w] for k in ids]) for w in ("u2", "cut"))
    truth = np.array([about[k]["label"] for k in ids])
    known, north = np.isin(truth, names), np.isin(truth, list(SPECIES))
    whole = lambda i: [0, 0, int(made[i]["width"]), int(made[i]["height"])]  # noqa: E731
    box = lambda i: json.loads(made[i]["box"]) or whole(i)  # noqa: E731
    same = np.array([overlap(box(i), box(j)) for i, j in zip(old, new, strict=True)])
    outlined = np.array([usable(json.loads(made[j]["whole"])) for j in new])
    finder = np.array([who[k] for k in ids])
    people = np.unique(finder)
    first = np.isin(finder, np.random.default_rng(19).choice(people, len(people) // 2, replace=False))
    ways = {"u2": old, "cut": new, "cut if outlined": np.where(outlined, new, old)}
    for least in (0.2, 0.35, 0.5, 0.65, 0.8):
        ways[f"cut below {least}"] = np.where(outlined & (same < least), new, old)
    ways = {k: (s[i], int((i != old).sum())) for k, i in ways.items()}
    for least in (0.35, 0.5, 0.65, 0.8, 1.01):  # a look at both places where they differ
        apart = same < least
        ways[f"both below {least}"] = (np.where(apart[:, None], (s[old] + s[new]) / 2, s[old]), int(apart.sum()))  # fmt: skip
    short = np.isin(names, list(SPECIES))
    out = []
    for way, (found, changed) in ways.items():
        hit = names[found.argmax(1)] == truth
        near = names[short][found[:, short].argmax(1)] == truth
        row = dict(way=way, changed=changed)
        for part, some in dict(first=first, second=~first).items():
            row |= {
                part: int(hit[some & known].sum()), f"{part}_of": int((some & known).sum()),
                f"{part}_northern_33": int(near[some & north].sum()), f"{part}_northern_of": int((some & north).sum()),
            }  # fmt: skip
        out.append(row)
        print(*(f"{k}={v}" for k, v in row.items()))
    print("boxes that overlap by less than half:", int((same < 0.5).sum()), "of", len(ids), "- outlined", int(outlined.sum()))  # fmt: skip
    with open("results/E019/boxes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


def sheet(n=96, across=12, side=230):
    from PIL import Image, ImageDraw

    made = list(csv.DictReader(open(HOME / "boxes-found.csv")))
    by = {(r["id"], r["way"]): r for r in made}
    boxes = {k: [json.loads(by[k, w]["box"]) for w in ("u2", "cut")] for k, _ in by}
    apart = [k for k, (a, b) in boxes.items() if a and b and overlap(a, b) < 0.5]
    some = sorted(np.random.default_rng(19).permutation(sorted(apart))[:n].tolist())
    held = {}
    for p in sorted(HOME.glob("photos-*.tar")):
        with tarfile.open(p) as t:
            held |= {m.name[7:-4]: t.extractfile(m).read() for m in t if m.isfile() and m.name[7:-4] in set(some)}  # fmt: skip
    page = Image.new("RGB", (across * side, -(-len(some) // across) * side), "white")
    pen = ImageDraw.Draw(page)
    for i, k in enumerate(some):
        im = Image.open(io.BytesIO(held[k])).convert("RGB")
        scale = im.width / int(by[k, "u2"]["width"])
        draw = ImageDraw.Draw(im)
        for box, colour in zip(boxes[k], ("red", "lime"), strict=True):
            draw.rectangle([v * scale for v in box], outline=colour, width=5)
        im.thumbnail((side - 6, side - 18))
        x, y = i % across * side, i // across * side
        page.paste(im, (x, y + 14))
        pen.text((x + 2, y + 1), str(i + 1), fill="black")
    page.save(HOME / "apart.jpg", quality=88)
    (HOME / "apart.json").write_text(json.dumps(some))
    print(len(apart), "differ,", len(some), "drawn")


if __name__ == "__main__":
    dict(score=score, sheet=sheet)[sys.argv[1]]()
