"""Difference hashes of every teaching and spent photograph against the new ones, on processors. Finds the same picture under another name."""

import csv
import glob
import io
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

from skullbench.common import orientations
from skullbench.photos import index, read

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
where = index("/kaggle/input")


def hashed(name):
    try:
        with Image.open(io.BytesIO(read(where[name]))) as im:
            return [h.to_bytes(32, "big") for h in orientations(im.convert("RGB"))]
    except OSError:
        return [bytes(32)] * 4


if __name__ == "__main__":
    old = [r["name"] for r in csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['table']}", recursive=True)[0])) if r["name"] in where]
    new = sorted(n for n in where if n.startswith("fresh/"))
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        a = list(pool.map(hashed, old, chunksize=64))
        b = list(pool.map(hashed, new, chunksize=16))
    print(len(old), "old", len(new), "new", round(time.time() - start), "s", flush=True)
    a = np.array([[np.frombuffer(h, np.uint8) for h in four] for four in a])
    out = []
    for n, four in zip(new, b, strict=True):
        gap = np.bitwise_count(a ^ np.frombuffer(four[0], np.uint8)).sum(-1).min(1)
        for i in np.argsort(gap)[:3]:
            if gap[i] <= SETTINGS["most"]:
                out.append([n, old[i], int(gap[i])])
    out.sort(key=lambda r: r[2])
    csv.writer(open("/kaggle/working/hashes.csv", "w"), lineterminator="\n").writerows(out)
    print(len(out), "pairs", round(time.time() - start), "s")
