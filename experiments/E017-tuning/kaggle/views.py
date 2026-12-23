"""Which thumbnails show a skull from below, above or the side. Learns from judgements by eye.

Never sees a species name. Writes the chance of each view for every thumbnail, and how well
held-out finders are told apart for each encoder that was tried.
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
from skullbench.photos import index  # noqa: E402

VIEWS = ("below", "above", "side", "none")
SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
places = {k.split("/")[-1].split(".")[0]: v for k, v in index("/kaggle/input").items() if "thumbs/" in k}
ids = sorted(places)
judged = {r["id"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/labels.csv", recursive=True)[0]))}
known = [k for k in ids if k in judged]
print(len(ids), "thumbnails", len(known), "judged", round(time.time() - start), "s", flush=True)
at = {k: i for i, k in enumerate(ids)}
y = torch.tensor([VIEWS.index(judged[k]["view"]) for k in known]).cuda()
fold = torch.tensor([int(judged[k]["who"], 16) % 5 for k in known]).cuda()


def learn(x, y, amount, steps=400):
    """Softmax regression with views equal, by full-batch descent."""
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


def unit(x):
    return torch.nn.functional.normalize(x, dim=-1) * 5


results, vectors = {}, {}
for name in SETTINGS["encoders"]:
    x = gpu.embed(name, gpu.visual(name), [places[k] for k in ids], batch=128)[:, 0]
    np.save(f"/kaggle/working/thumbs-{name}.npy", x)
    vectors[name] = x
    print(name, x.shape, round(time.time() - start), "s", flush=True)
sources = {n: [n] for n in vectors} | ({"all": list(vectors)} if len(vectors) > 1 else {})
best = None
for name, parts in sources.items():
    z = torch.cat([unit(torch.tensor(vectors[p], dtype=torch.float32, device="cuda")) for p in parts], 1)
    x = z[[at[k] for k in known]]
    for amount in (1e-4, 1e-3, 1e-2):
        found = torch.zeros(len(known), 4, device="cuda")
        for f in range(5):
            w, b = learn(x[fold != f], y[fold != f], amount)
            found[fold == f] = (x[fold == f] @ w + b).softmax(1)
        right = [float((found.argmax(1)[y == v] == v).float().mean()) for v in range(4)]
        usable, chance = y != 3, 1 - found[:, 3]
        table = {t: [float((chance >= t)[usable].float().mean()), float(usable[chance >= t].float().mean())] for t in (0.3, 0.5, 0.7, 0.9)}
        results[f"{name} {amount}"] = dict(right=right, found_and_pure=table)
        print(name, amount, [round(r, 3) for r in right], {t: [round(v, 3) for v in p] for t, p in table.items()}, flush=True)
        score = float(np.mean(right))
        if best is None or score > best[0]:
            w, b = learn(x, y, amount)
            best = score, f"{name} {amount}", (z @ w + b).softmax(1).cpu().numpy(), found.cpu().numpy()
json.dump(dict(results=results, chosen=best[1]), open("/kaggle/working/views.json", "w"), indent=1)
with open("/kaggle/working/chances.csv", "w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["id", *VIEWS, "judged"])
    held = {k: i for i, k in enumerate(known)}
    for i, k in enumerate(ids):
        row = best[3][held[k]] if k in held else best[2][i]
        out.writerow([k, *(round(float(v), 3) for v in row), int(k in held)])
print("chosen", best[1], round(time.time() - start), "s")
