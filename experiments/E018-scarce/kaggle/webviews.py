"""Which new pictures show a skull from below, above or the side, by the sorting model of E017.

The model is fitted again from the vectors that E017 left behind and is stored this time. It never sees a name. The crop vector of
the tuned encoder is kept as well, to find pictures that show the same skull.
"""

import csv
import glob
import json
import os
import subprocess
import time

import numpy as np

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
import torch  # noqa: E402

from skullbench import gpu  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402

VIEWS = ("below", "above", "side", "none")
SETTINGS = json.loads(os.environ["JOB"])
start = time.time()


def unit(x):
    return torch.nn.functional.normalize(x, dim=-1) * 5


def learn(x, y, amount, steps=400):
    """Softmax regression with views equal, as in views.py of E017."""
    w = torch.zeros(x.shape[1], 4, device="cuda", requires_grad=True)
    b = torch.zeros(4, device="cuda", requires_grad=True)
    share = 1 / torch.bincount(y, minlength=4).float()
    best = torch.optim.LBFGS([w, b], max_iter=steps, line_search_fn="strong_wolfe")

    def closure():
        best.zero_grad()
        loss = torch.nn.functional.cross_entropy(x @ w + b, y, weight=share) + amount * w.square().sum()
        loss.backward()
        return loss

    best.step(closure)
    return w.detach(), b.detach()


old = os.path.dirname(glob.glob("/kaggle/input/**/chances.csv", recursive=True)[0])
ids = [r["id"] for r in csv.DictReader(open(f"{old}/chances.csv"))]
judged = {r["id"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/labels.csv", recursive=True)[0]))}
known = [i for i, k in enumerate(ids) if k in judged]
y = torch.tensor([VIEWS.index(judged[ids[i]]["view"]) for i in known]).cuda()
x = torch.cat([unit(torch.tensor(np.load(f"{old}/thumbs-{e}.npy")[known], dtype=torch.float32).cuda()) for e in SETTINGS["encoders"]], 1)
fold = torch.tensor([int(judged[ids[i]]["who"], 16) % 5 for i in known]).cuda()
for amount in (1e-3, 1e-2):
    right = torch.zeros(4)
    for f in range(5):
        w, b = learn(x[fold != f], y[fold != f], amount)
        guess = (x[fold == f] @ w + b).argmax(1)
        right += torch.tensor([float(((guess == v) & (y[fold == f] == v)).sum()) for v in range(4)])
    print("held-out finders", amount, (right / torch.bincount(y, minlength=4).cpu()).tolist(), flush=True)
w, b = learn(x, y, SETTINGS["amount"])
np.savez("/kaggle/working/sorter.npz", w=w.cpu().numpy(), b=b.cpu().numpy(), encoders=SETTINGS["encoders"])

places = {k: v for k, v in index(nearby("/kaggle/input", "/tmp/photos")).items() if k.split("/")[0] in SETTINGS["folders"]}
names = sorted(places)
if SETTINGS.get("only"):  # the rough sort already dropped the rest
    names = sorted({r["name"] for r in csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['only']}", recursive=True)[0]))} & set(names))
print(len(names), "new pictures", round(time.time() - start), "s", flush=True)
z = []
for e in SETTINGS["encoders"]:
    v = gpu.embed(e, gpu.visual(e), [places[k] for k in names], batch=128)[:, 0]
    np.save(f"/kaggle/working/web-{e}.npy", v)
    z.append(unit(torch.tensor(v, dtype=torch.float32, device="cuda")))
    print(e, round(time.time() - start), "s", flush=True)
chance = (torch.cat(z, 1) @ w + b).softmax(1).cpu().numpy()
with open("/kaggle/working/web-chances.csv", "w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["name", *VIEWS])
    for k, row in zip(names, chance, strict=True):
        out.writerow([k, *(round(float(v), 3) for v in row)])
print("likely skulls", int((chance[:, 3] < 0.5).sum()), "of", len(names), round(time.time() - start), "s")
