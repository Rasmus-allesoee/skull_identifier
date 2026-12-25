"""Skulls pasted into photographs by finders, on a processor machine. Museum skulls, or with the setting finds other finders' skulls.

Grounds come from finders who teach, picked at random among all species and the same side, so no ground stands for a name.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor

subprocess.run("pip install -q onnxruntime", shell=True, check=True)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import ground  # noqa: E402
from skullbench.paste import LONG, chance, cutout, lifted, paste, plainly, seat  # noqa: E402
from skullbench.photos import Shards, index, read  # noqa: E402
from skullid.crop import Masker  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
rows = list(csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS.get('table', 'gap.csv')}", recursive=True)[0])))
where = index("/kaggle/input")
rows = [r for r in rows if r["name"] in where and r["role"] == "teach"]
finds = {v: [r for r in rows if r["world"] == "finds" and r["view"] == v and r["reviewed"] == "1"] for v in ("below", "above", "side")}
# With the setting outlines, only skulls and finds with a trusted outline from outline.py are used.
masks = {}
for p in glob.glob("/kaggle/input/**/outline-[0-9]*.csv", recursive=True) if SETTINGS.get("outlines") else []:
    masks |= {r["name"]: where[r["file"]] for r in csv.DictReader(open(p)) if ground.believed(r) and r["file"] in where}
if masks:
    finds = {v: [r for r in some if r["name"] in masks] for v, some in finds.items()}
masker = None
NAME = (SETTINGS.get("name") or ("moved" if SETTINGS.get("finds") else "pasted")) + f"-{SETTINGS['part']}"


def opened(r):
    return Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")


def traced(r, size):
    """The stored outline of a photograph at the size asked for."""
    return Image.open(io.BytesIO(read(masks[r["name"]]))).convert("L").resize(size, Image.Resampling.BILINEAR)


def work(r):
    """Several pictures of one museum skull, each in another photograph."""
    global masker
    masker = masks or masker or Masker(glob.glob("/kaggle/input/**/u2netp.onnx", recursive=True)[0])
    rng = chance(r["name"], SETTINGS["seed"])
    out = []
    try:
        im = opened(r)
        im.thumbnail((900, 900))
        if masks:
            alpha = traced(r, im.size)
        else:
            alpha = lifted(im, masker) if r["world"] == "finds" else cutout(im, masker)
        if alpha is None or (np.asarray(alpha) > 128).mean() < 0.12:
            return r["name"], out
        # The last versions lie on an even ground, so that neither cloth nor grass stands for a kind of skull.
        for _ in range(SETTINGS.get("plain", 0)):
            made = plainly(im, alpha, rng, r["view"] == "side")
            if made:
                held = io.BytesIO()
                made.save(held, "JPEG", quality=int(rng.integers(75, 95)))
                out.append(("plain", held.getvalue()))
        for _ in range(SETTINGS["versions"] * 5):
            if len(out) == SETTINGS["versions"] + SETTINGS.get("plain", 0):
                break
            f = finds[r["view"]][rng.integers(len(finds[r["view"]]))]
            find = opened(f)
            find.thumbnail((LONG, LONG))
            mask = np.asarray(traced(f, find.size)) > 110 if masks else seat(find, masker)
            made = mask is not None and paste(im, alpha, find, mask, rng, r["view"] == "side")
            if made:
                held = io.BytesIO()
                made.save(held, "JPEG", quality=92)
                out.append((f["name"], held.getvalue()))
    except Exception as e:  # one odd photograph must not stop the rest
        print(r["name"], repr(e)[:160], flush=True)
    return r["name"], out


if __name__ == "__main__":
    start, count = time.time(), {}
    todo = []
    for i in np.random.default_rng(0).permutation(len(rows)):
        r = rows[i]
        key = r["label"], r["view"]
        wanted = (r["world"] == "finds") == SETTINGS.get("finds", False) and (r["label"] in SETTINGS["species"] or not SETTINGS["species"])
        most = SETTINGS["most"] if r["label"] in SPECIES else SETTINGS.get("strangers", SETTINGS["most"])
        if wanted and count.get(key, 0) < most and (not masks or r["name"] in masks):
            count[key] = count.get(key, 0) + 1
            todo.append(r)
    todo = todo[SETTINGS["part"] :: SETTINGS["parts"]]
    print(len(todo), "skulls to paste", {v: len(f) for v, f in finds.items()}, "finds", flush=True)
    known = {r["name"]: r for r in todo}
    out, made = Shards(f"/kaggle/working/{NAME}"), 0
    with open(f"/kaggle/working/{NAME}.csv", "w") as f, ProcessPoolExecutor(os.cpu_count()) as pool:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["name", "label", "genus", "family", "view", "of", "ground"])
        for n, (name, some) in enumerate(pool.map(work, todo, chunksize=4), 1):
            r = known[name]
            for v, (under, data) in enumerate(some):
                new = f"{NAME.split('-')[0]}/{SETTINGS['seed']}-{name.replace('/', '_').rsplit('.', 1)[0]}-{v}.jpg"
                out.add(new, data)
                table.writerow([new, r["label"], r["genus"], r["family"], r["view"], name, under])
                made += 1
            if n % 100 == 0:
                print(n, "skulls", made, "pictures", round(time.time() - start), "s", flush=True)
    out.close()
    print("done", len(todo), made, round(time.time() - start), "s")
