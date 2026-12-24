"""Vectors of blind crops from a tuned encoder, and the teaching photographs that look most like each of them.

Names of species never reach this machine. A cosine near one marks a photograph that already taught.
"""

import glob
import json
import os
import subprocess
import time

import numpy as np

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
from skullbench import gpu  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402
from skullbench.tune import tuned  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
where = {k: v for k, v in index(nearby("/kaggle/input", "/tmp/photos")).items() if k.split("/")[0] in SETTINGS["folders"]}
names = sorted(where)
print(len(names), "crops", round(time.time() - start), "s", flush=True)
for run in SETTINGS["runs"]:
    place = os.path.dirname([p for p in glob.glob("/kaggle/input/**/tuned.pt", recursive=True) if f"/skull-{run}/" in p][0])
    x = gpu.embed(SETTINGS["encoder"], tuned(gpu.visual(SETTINGS["encoder"], SETTINGS["size"]), f"{place}/tuned.pt", 1.0), [where[n] for n in names], SETTINGS["size"], gpu.three, 32, say=50)
    x = x.astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    np.save(f"/kaggle/working/{run}-whole.npy", x[:, 0].astype(np.float16))
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    np.save(f"/kaggle/working/{run}.npy", x.astype(np.float16))
    old, seen = np.load(f"{place}/tuned-1.0.npy").astype(np.float32), json.load(open(f"{place}/names.json"))
    near = x @ old.T
    top = np.argsort(-near, 1)[:, :3]
    json.dump({n: [[seen[j], round(float(near[i, j]), 4)] for j in top[i]] for i, n in enumerate(names)}, open(f"/kaggle/working/{run}-near.json", "w"))
    print(run, round(time.time() - start), "s", flush=True)
json.dump(names, open("/kaggle/working/names.json", "w"))
