"""Post hoc test of a fox and grid-paper shortcut in the Naturalis bank. Exploratory."""

import json
import signal
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from freeze11 import HERE, OUT, reviewed, scored
from PIL import Image

sys.path.insert(0, str(HERE.parent / "E009-replication"))
sys.path.append(str(HERE.parent / "E008-background"))
sys.path.append(str(HERE.parent / "E007-depth"))

from skullbench import bank  # noqa: E402
from skullbench.common import write  # noqa: E402
from skullid.dino import Encoder  # noqa: E402

RESULTS = Path("results/E011")


def masks(key):
    folder = "E011" if key.startswith("11-") else "E009" if key.startswith("9-") else "E008"
    with Image.open(Path("runs") / folder / "masks" / (key + ".png")) as im:
        return im.convert("L").point(lambda x: 255 if x >= 128 else 0)


def backdrop(im, mask):
    """Name the photographed background from pixels outside the skull mask."""
    outside = np.asarray(im)[np.asarray(mask) == 0]
    r, g, b = np.median(outside, axis=0)
    if max(r, g, b) < 60:
        return "black"
    return "blue grid" if b > r + 8 else "other"


def work(items):
    encode = Encoder(Path("runs/E006/dinov2.onnx"))
    out = {}
    for key, im, mask in items:
        black = Image.new("RGB", im.size)
        out[key] = dict(
            skull=encode(Image.composite(im, black, mask)),
            ground=encode(Image.composite(black, im, mask)),
        )
    return out


def vectors(images):
    path = OUT / "shortcut.json"
    if not path.exists():
        items = [(k, im, masks(k)) for k, im in images.items()]
        with Pool(2) as pool:
            parts = pool.map(work, [items[i::2] for i in range(2)])
        path.write_text(json.dumps({k: v for p in parts for k, v in p.items()}))
    return json.loads(path.read_text())


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def predict(train, y, query, labels):
    centres = unit(np.stack([train[y == k].sum(0) for k in labels]))
    return labels[int(np.argmax(centres @ query))]


if __name__ == "__main__":
    signal.alarm(300)
    from freeze9 import prepare

    reference, features = bank.load()
    _, train_images, _, _, images, _ = prepare()
    images = train_images | images
    _, keep, targets = reviewed()
    data = vectors(images | targets)
    keep = scored(keep)
    labels = sorted({r["label"] for r in reference})
    y = np.array([r["label"] for r in reference])
    kinds = {k: backdrop(im, masks(k)) for k, im in (images | targets).items()}
    counts = Counter((r["label"], kinds[r["key"]]) for r in reference)
    write(
        RESULTS / "backdrops.csv",
        [dict(label=a, backdrop=b, skulls=n) for (a, b), n in sorted(counts.items())],
    )
    print(sorted(counts.items()))
    crops = {r["key"]: features[r["key"]]["crop"] for r in reference}
    crops |= {
        k: v["rgb"] for k, v in json.loads((OUT / "vectors.json").read_text())["data"].items()
    }
    arms = dict(crop=crops, skull={k: v["skull"] for k, v in data.items()})
    arms["ground"] = {k: v["ground"] for k, v in data.items()}
    rows = []
    for arm, table in arms.items():
        x = unit(np.array([table[r["key"]] for r in reference]))
        for panel in ("within", "collection", "field"):
            chosen = reference if panel == "within" else [r for r in keep if r["kind"] == panel]
            hits, false_fox = {}, 0
            for i, r in enumerate(chosen):
                rest = np.arange(len(reference)) != (i if panel == "within" else -1)
                q = unit(np.array(table[r["key"]]))
                guess = predict(x[rest], y[rest], q, labels)
                hits.setdefault(r["label"], []).append(guess == r["label"])
                false_fox += guess == "Vulpes vulpes" != r["label"]
            for label, h in sorted(hits.items()):
                rows.append(dict(arm=arm, panel=panel, truth=label, n=len(h), correct=sum(h)))
            total = {
                k.split()[0][:6] + k.split()[1][:4]: f"{sum(h)}/{len(h)}"
                for k, h in hits.items()
            }
            print(arm, panel, total, "false fox", false_fox)
    write(RESULTS / "shortcut.csv", rows)
