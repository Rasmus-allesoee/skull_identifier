"""The ground test again with the voted outlines. The same finds on their own ground, on that of another finder and on plain grey.

The pictures of 24 December were cut out by the small outline model, and some lost their horns, most of the skull or kept a second one. Here the
skull keeps its place, size, colour and light as before. The other ground belongs to another species, and of forty random ones the one is taken whose own
skull lay where the new skull lies, so that hardly any patch shows. "other" are grounds that teachers lie on too, "unseen" are those of other tested finds.
Reads runs/E018, writes runs/E018/upload/ways2/ways2-0.tar and a page to look at.
"""

import csv
import glob
import io
import json
import re
import tarfile
from pathlib import Path

import numpy as np
from PIL import Image

from skullbench import ground
from skullbench.paste import chance, emptied
from skullbench.photos import Shards, index, read

HOME = Path("runs/E018")
OUT = HOME / "upload/ways2"
TRIES = 40


def picture(place, mode="RGB"):
    return Image.open(io.BytesIO(read(place))).convert(mode)


def solid(place, size):
    return np.asarray(picture(place, "L").resize(size)) > 40


def best(alpha, choices, masks, rng):
    """The candidate whose hole the skull hides best, and the share of the hole that stays in sight."""
    cover, seen = np.asarray(alpha) > 128, []
    for i in rng.permutation(len(choices))[:TRIES]:
        hole = solid(masks[choices[i]], alpha.size)
        seen.append(((hole & ~cover).mean(), choices[i]))
    return min(seen)


if __name__ == "__main__":
    rows = {
        ground.stem(r["name"]): r for r in csv.DictReader(open(HOME / "free-gap/teach.csv"))
    }
    worth = {
        ground.stem(r["name"]): r for r in csv.DictReader(open(HOME / "free-gap/outlines.csv"))
    }
    old = index(HOME / "ways")
    stored = {}
    for p in glob.glob(str(HOME / "outlines/*/outline-*.tar")):
        with tarfile.open(p) as tar:
            stored |= {m.name: (p, m.offset_data, m.size) for m in tar if m.isfile()}
    masks = {
        re.sub(r"^outline/|\.png$", "", n): v
        for n, v in stored.items()
        if n.startswith("outline/")
    }
    empty = {
        re.sub(r"^empty/|\.jpg$", "", n): v for n, v in stored.items() if n.startswith("empty/")
    }
    tests = sorted({n.split("/")[-1].rsplit("-", 1)[0] for n in old})
    tests = [s for s in tests if ground.believed(worth[s])]
    owners = {r["who"] for s, r in rows.items() if s in set(tests)}
    teachers = [
        s
        for s in sorted(empty)
        if s in rows
        and rows[s]["role"] == "teach"
        and rows[s]["world"] == "finds"
        and rows[s]["who"] not in owners
    ]
    print(len(tests), "finds,", len(teachers), "grounds of teachers")
    own = {s: picture(old[f"ways/{s}-own.jpg"]) for s in tests}
    alpha = {s: picture(masks[s], "L").resize(own[s].size) for s in tests}
    bare = {
        s: emptied(np.asarray(own[s], np.float32), np.asarray(alpha[s]) > 40, chance(s, 7))
        for s in tests
    }
    bare = {
        s: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        for s, a in bare.items()
        if a is not None
    }
    OUT.mkdir(parents=True, exist_ok=True)
    shards, shown, table = Shards(OUT / "ways2"), [], []
    for s in tests:
        rng, label, made = (
            chance(s, 9),
            rows[s]["label"],
            {"own": own[s], "grey": Image.new("RGB", own[s].size, (128,) * 3)},
        )
        under = dict(
            other=[t for t in teachers if rows[t]["label"] != label],
            unseen=[
                t
                for t in bare
                if rows[t]["label"] != label and rows[t]["who"] != rows[s]["who"]
            ],
        )
        for kind, choices in under.items():
            left, t = best(alpha[s], choices, masks, rng)
            made[kind] = (picture(empty[t]) if kind == "other" else bare[t]).resize(
                own[s].size, Image.Resampling.BICUBIC
            )
            table.append((s, kind, t, round(float(left), 4)))
        made = {
            k: im if k == "own" else Image.composite(own[s], im, alpha[s])
            for k, im in made.items()
        }
        for kind, im in made.items():
            held = io.BytesIO()
            im.save(held, "JPEG", quality=95)
            shards.add(f"ways2/{s}-{kind}.jpg", held.getvalue())
        shown.append(made)
    shards.close()
    with open(OUT / "ways2.csv", "w") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [("find", "kind", "ground", "patch"), *table]
        )
    (OUT / "truth.json").write_text(json.dumps({s: rows[s]["label"] for s in tests}))
    print(
        "patch in sight, median and worst",
        {
            k: np.round(np.quantile([r[3] for r in table if r[1] == k], [0.5, 1]), 3).tolist()
            for k in ("other", "unseen")
        },
    )
    page = Image.new("RGB", (4 * 4 * 150, 8 * 150), "white")
    for n, i in enumerate(np.random.default_rng(3).permutation(len(shown))[:32]):
        for j, kind in enumerate(("own", "other", "unseen", "grey")):
            im = shown[i][kind].copy()
            im.thumbnail((146, 146))
            page.paste(im, ((n % 4 * 4 + j) * 150, n // 4 * 150))
    page.save(HOME / "ways2-look.jpg", quality=88)
