"""Pictures to compare outline models on, in runs/E018/upload/segment.

python segment18.py make | score MASKS | sheet MASKS SEED OUT.jpg FROM TO MODEL...
drawn: museum skulls from the green cloth in Vancouver, where colour alone gives the exact outline, laid on the grounds of spent finds.
real: random finds of the spent tests and museum teachers, which are judged by eye. Nothing locked is used.
score measures every model on the drawn ones. sheet shows real ones with the models in another order for each photograph and writes the
order beside the picture, so that the eye does not know whom it judges.
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

from skullbench.paste import chance, paste, seat
from skullid.crop import Masker

OUT, BANK = Path("runs/E018/upload/segment"), Path("runs/bank")
# Seen by eye: a second skull stayed on the ground, or cloth shows inside an arch and counts as bone.
SPOILT = (9, 15, 35, 54, 76, 78, 86, 87)
SPENT = ("tuning-confirmation-v1", "views-confirmation-v1")


def key(im):
    """Exact outline of a skull on green cloth, from colour alone. None when bone and cloth are too close."""
    a = np.asarray(im, np.float32)
    d = nd.gaussian_filter(a[..., 0] - a[..., 1], 0.7)
    cloth = np.percentile(np.concatenate([d[:8].ravel(), d[-8:].ravel(), d[:, :8].ravel(), d[:, -8:].ravel()]), 40)
    bone = np.percentile(d, 90)
    if bone - cloth < 18:
        return None
    t = np.clip((d - cloth - 0.3 * (bone - cloth)) / (0.25 * (bone - cloth)), 0, 1)
    light = nd.gaussian_filter(a.mean(2), 0.7)
    # The printed grid is black, not green, so it has to go by its darkness. Shadows inside bone come back as filled holes.
    marks, count = nd.label((t > 0.5) & (light > np.median(light[t > 0.5]) * 0.36))
    if not count:
        return None
    size = np.bincount(marks.ravel())
    size[0] = 0
    core = marks == size.argmax()
    marks, count = nd.label(nd.binary_fill_holes(core) & ~core)
    if count:
        at = np.arange(1, count + 1)
        level, size = nd.mean(t, marks, at), np.bincount(marks.ravel())[1:]
        core |= np.isin(marks, at[(level > 0.45) | (size < 0.0008 * core.size)])
    soft = nd.gaussian_filter(core.astype(np.float32), 0.6)
    out = np.clip(np.where(core, np.maximum(t, 0.5), t) * np.clip(soft * 2, 0, 1), 0, 1)
    out[nd.binary_erosion(core)] = 1
    return Image.fromarray((out * 255).astype(np.uint8))


def opened(folder, name):
    return Image.open(BANK / folder / "crops" / name).convert("RGB")


def make(drawn=96, real=96, museum=24):
    rng = np.random.default_rng(20)
    (OUT / "pictures").mkdir(parents=True, exist_ok=True)
    (OUT / "truth").mkdir(exist_ok=True)
    rows = list(csv.DictReader(open("runs/E018/upload/full/full.csv")))
    finds = [r for r in rows if r["role"] == "check" and r["world"] == "finds" and r["name"].split("/")[0] in SPENT]
    finds = [finds[i] for i in rng.permutation(len(finds))]
    out = []
    for i, r in enumerate(finds[:real]):
        opened(*r["name"].split("/")).save(OUT / f"pictures/real-{i:03}.jpg", quality=95)
        out.append(dict(name=f"real-{i:03}", kind="find", of=r["name"], ground=""))
    others = [r for r in rows if r["world"] == "museums" and (BANK / r["name"].split("/")[0] / "crops" / r["name"].split("/")[1]).exists()]
    for i, j in enumerate(rng.permutation(len(others))[:museum]):
        opened(*others[j]["name"].split("/")).save(OUT / f"pictures/museum-{i:03}.jpg", quality=95)
        out.append(dict(name=f"museum-{i:03}", kind="museum", of=others[j]["name"], ground=""))
    records = json.loads((BANK / "scarce-teachers-v2/records.json").read_text())
    skulls = [r for r in records if "Cowan" in r["source"]]
    order, masker, n = iter(rng.permutation(len(skulls))), Masker(), 0
    for r in finds[real:]:
        if n == drawn:
            break
        find = opened(*r["name"].split("/"))
        find.thumbnail((900, 900))
        mask = seat(find, masker)
        if mask is None:
            continue
        s = skulls[next(order)]
        im = opened("scarce-teachers-v2", s["key"] + ".jpg")
        alpha = key(im)
        done = alpha and paste(im, alpha, find, mask, chance(r["name"], 20), outline=True)
        if done:
            done[0].save(OUT / f"pictures/drawn-{n:03}.jpg", quality=95)
            done[1].save(OUT / f"truth/drawn-{n:03}.png")
            out.append(dict(name=f"drawn-{n:03}", kind="drawn", of=s["key"], ground=r["name"]))
            n += 1
    out = [r for r in out if r["name"] not in {f"drawn-{i:03}" for i in SPOILT}]
    with open(OUT / "segment.csv", "w") as f:
        table = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        table.writeheader()
        table.writerows(out)
    print(len(out), n)


def worth(found, truth):
    """How good one mask is. Overlap, thin bone kept, ground kept as a share of the skull, and the outline within two pixels."""
    f, t = found > 127, truth > 127
    disc = np.hypot(*np.mgrid[-6:7, -6:7]) <= 6
    thin = t & ~nd.binary_opening(t, disc)
    edge = lambda m: m & ~nd.binary_erosion(m)  # noqa: E731
    near = lambda m: nd.distance_transform_edt(~edge(m)) <= 2  # noqa: E731
    exact, whole = (near(t)[edge(f)].mean() if f.any() else 0), near(f)[edge(t)].mean() if f.any() else 0
    return dict(
        overlap=(f & t).sum() / (f | t).sum(),
        bone=(f & t).sum() / t.sum(),
        thin=(f & thin).sum() / max(thin.sum(), 1),
        ground=(f & ~t).sum() / t.sum(),
        outline=2 * exact * whole / max(exact + whole, 1e-6),
    )


def score(folder):
    names = [r["name"] for r in csv.DictReader(open(OUT / "segment.csv")) if r["kind"] == "drawn"]
    truth = {n: np.asarray(Image.open(OUT / f"truth/{n}.png")) for n in names}
    seconds, out = json.loads((folder / "seconds.json").read_text()), []
    for way in sorted(p.name for p in folder.iterdir() if p.is_dir()):
        rows = [worth(np.asarray(Image.open(folder / way / f"{n}.png")), truth[n]) for n in names]
        each = {k: np.array([r[k] for r in rows]) for k in rows[0]}
        out.append(
            dict(model=way, pictures=len(names), **{k: round(float(v.mean()), 4) for k, v in each.items()},
                 worst_tenth_overlap=round(float(np.quantile(each["overlap"], 0.1)), 4), below_90=int((each["overlap"] < 0.9).sum()),
                 seconds=round(seconds.get(way, 0), 2))
        )  # fmt: skip
    out.sort(key=lambda r: -r["outline"])
    for r in out:
        print(*(f"{v:>14}" if isinstance(v, str) else f"{v:8}" for v in r.values()))
    print(*out[0])
    return out


def sheet(folder, seed, target, first, last, ways, cell=210):
    """Photograph and cut-outs on blue, two photographs a row, models in a hidden order."""
    names = [r["name"] for r in csv.DictReader(open(OUT / "segment.csv")) if r["kind"] != "drawn"][first:last]
    wide, order = len(ways) + 1, {}
    page = Image.new("RGB", (2 * wide * cell, -(-len(names) // 2) * cell), "white")
    for i, n in enumerate(names):
        im = Image.open(OUT / f"pictures/{n}.jpg").convert("RGB")
        order[n] = [ways[j] for j in np.random.default_rng([seed, first + i]).permutation(len(ways))]
        blue = Image.new("RGB", im.size, (40, 90, 220))
        cells = [im] + [Image.composite(im, blue, Image.open(folder / w / f"{n}.png")) for w in order[n]]
        for j, c in enumerate(cells):
            c.thumbnail((cell - 4, cell - 4))
            page.paste(c, ((i % 2 * wide + j) * cell, i // 2 * cell))
    page.save(target, quality=88)
    Path(target).with_suffix(".json").write_text(json.dumps(order))


if __name__ == "__main__":
    what = sys.argv[1:]
    if what[:1] == ["make"]:
        make()
    elif what[:1] == ["score"]:
        score(Path(what[1]))
    elif what[:1] == ["sheet"]:
        sheet(Path(what[1]), int(what[2]), what[3], int(what[4]), int(what[5]), what[6:])
    else:
        sys.exit(__doc__)
