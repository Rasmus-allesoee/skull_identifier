"""Which new thumbnails show a skull from below, above or the side. The sorting model of E017 on processors alone.

It never sees a species name. The layer is learned again from the vectors that E017 stored, so that only the new thumbnails have to be described.
"""

import csv
import glob
import json
import os
import subprocess
import time

subprocess.run("pip install -q open_clip_torch timm 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402

from skullbench import gpu  # noqa: E402
from skullbench.photos import index  # noqa: E402

VIEWS = ("below", "above", "side", "none")
SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
find = lambda name: glob.glob(f"/kaggle/input/**/{name}", recursive=True)[0]  # noqa: E731
torch.set_num_threads(os.cpu_count())
def unit(x):
    return (
    torch.nn.functional.normalize(torch.as_tensor(np.asarray(x, np.float32)), dim=-1) * 5
)  # noqa: E731
ids = [r["id"] for r in csv.DictReader(open(find("chances.csv")))]
judged = {r["id"]: r for r in csv.DictReader(open(find("labels.csv")))}
known = [i for i, k in enumerate(ids) if k in judged]
y = torch.tensor([VIEWS.index(judged[ids[i]]["view"]) for i in known])
old = torch.cat(
    [
        unit(np.load(find(f"thumbs-{n}.npy"), mmap_mode="r")[known])
        for n in SETTINGS["encoders"]
    ],
    1,
)
w, b = torch.zeros(old.shape[1], 4, requires_grad=True), torch.zeros(4, requires_grad=True)
share, best = 1 / torch.bincount(y, minlength=4).float(), None
best = torch.optim.LBFGS([w, b], max_iter=400, line_search_fn="strong_wolfe")


def closure():
    best.zero_grad()
    loss = (
        torch.nn.functional.cross_entropy(old @ w + b, y, weight=share)
        + SETTINGS["amount"] * w.square().sum()
    )
    loss.backward()
    return loss


best.step(closure)
say(
    len(known),
    "judged pictures learned, right on themselves",
    round(float(((old @ w + b).argmax(1) == y).float().mean()), 3),
)
places = {
    k.split("/")[-1].split(".")[0]: v
    for k, v in index(
        os.path.dirname(
            glob.glob(f"/kaggle/input/**/{SETTINGS['from']}/**/thumbs-0.tar", recursive=True)[0]
        )
    ).items()
}
new = sorted(places)[SETTINGS["part"] :: SETTINGS["parts"]]
say(len(new), "of", len(places), "new thumbnails")
x = [
    unit(gpu.embed(n, gpu.visual(n), [places[k] for k in new], batch=16, say=40)[:, 0])
    for n in SETTINGS["encoders"]
]
with torch.no_grad():
    chance = (torch.cat(x, 1) @ w + b).softmax(1).numpy()
with open(f"/kaggle/working/chances-{SETTINGS['part']}.csv", "w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["id", *VIEWS])
    out.writerows(
        [k, *(round(float(v), 3) for v in row)] for k, row in zip(new, chance, strict=True)
    )
say("done", {t: int((1 - chance[:, 3] >= t).sum()) for t in (0.3, 0.5, 0.7, 0.9)})
