"""Crop the cranium out of museum photographs that were uploaded as archives."""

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

from skullbench import cards  # noqa: E402
from skullbench.photos import Shards, index, nearby, read  # noqa: E402
from skullid.encoders import Encoder  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
find = lambda name: glob.glob(f"/kaggle/input/**/{name}", recursive=True)[0]  # noqa: E731
places = index(nearby("/kaggle/input", "/tmp/photos"))
encoder, picker = None, dict(np.load(find("picker.npz")))


def cut(name):
    global encoder
    encoder = encoder or Encoder("dinov2-s", find("dinov2-s.onnx"), 1)
    try:
        with Image.open(io.BytesIO(read(places[name]))) as im:
            im = im.convert("RGB")
    except OSError:
        return name, None
    found = cards.cranium(im, encoder, picker)
    if found is None:
        return name, None
    crop, box, chance = found
    long, held = max(crop.size), io.BytesIO()
    crop.thumbnail((SETTINGS["long"],) * 2, Image.Resampling.LANCZOS)
    crop.save(held, "JPEG", quality=92)
    return name, (held.getvalue(), box, im.size, long, round(chance, 3))


part, parts = SETTINGS["part"], SETTINGS["parts"]
names = sorted(places)[part::parts]
print(len(names), "photographs", flush=True)
out, kept = Shards(f"/kaggle/working/museum-{part}"), 0
with open(f"/kaggle/working/museum-{part}.csv", "w") as f, ProcessPoolExecutor(os.cpu_count()) as pool:
    table = csv.writer(f, lineterminator="\n")
    table.writerow(["id", "x0", "y0", "x1", "y1", "width", "height", "long", "chance"])
    for n, (name, got) in enumerate(pool.map(cut, names, chunksize=8), 1):
        if got:
            data, box, size, long, chance = got
            stem, kept = name.split("/")[-1], kept + 1
            out.add(f"museum/{stem}", data)
            table.writerow([stem.split(".")[0], *box, *size, long, chance])
        if n % 500 == 0:
            print(n, kept, "kept", round(time.time() - start), "s", flush=True)
out.close()
print("done", kept, "of", len(names), round(time.time() - start), "s")
