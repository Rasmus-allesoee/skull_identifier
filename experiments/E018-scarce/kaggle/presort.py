"""A first rough sort of many small pictures on processors alone. Keeps nearly every skull and drops most of the rest.

The small DINOv2 describes the pictures that people judged in E013 to E016 and some that the sorting model of E017 was sure are no
skull. A straight line between the two is then drawn, and its threshold is set on finders it did not learn from.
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

from skullbench.photos import index, read  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, model = time.time(), None
MEAN, DEVIATION = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def described(places):
    """One vector per picture. Every process holds one model on one thread."""
    global model
    if model is None:
        import onnxruntime as ort

        o = ort.SessionOptions()
        o.intra_op_num_threads = o.inter_op_num_threads = 1
        model = ort.InferenceSession(glob.glob("/kaggle/input/**/dinov2-s.onnx", recursive=True)[0], o, providers=["CPUExecutionProvider"])
    out = []
    for p in places:
        try:
            with Image.open(io.BytesIO(read(p))) as im:
                im = im.convert("RGB")
                im.thumbnail((224, 224), Image.Resampling.BICUBIC)
                page = Image.new("RGB", (224, 224))
                page.paste(im, ((224 - im.width) // 2, (224 - im.height) // 2))
            a = (np.asarray(page, np.float32) / 255 - MEAN) / DEVIATION
        except OSError:
            a = np.zeros((224, 224, 3), np.float32)
        z = model.run(None, {model.get_inputs()[0].name: a.transpose(2, 0, 1)[None]})[0]
        out.append(np.asarray(z[0, 0], np.float32))  # the first of 257 tokens sums up the picture
    return np.array(out)


def many(pool, places):
    parts = [places[i : i + 64] for i in range(0, len(places), 64)]
    out = []
    for n, z in enumerate(pool.map(described, parts), 1):
        out.append(z)
        if n % 100 == 0:
            print(n * 64, "of", len(places), round(time.time() - start), "s", flush=True)
    x = np.concatenate(out)
    return x / np.linalg.norm(x, axis=1, keepdims=True).clip(1e-6)


if __name__ == "__main__":
    from sklearn.linear_model import LogisticRegression

    where = index("/kaggle/input")
    judged = {r["id"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/labels.csv", recursive=True)[0]))}
    sure = [r["id"] for r in csv.DictReader(open(glob.glob("/kaggle/input/**/chances.csv", recursive=True)[0])) if float(r["none"]) > 0.95 and r["id"] not in judged]
    rng = np.random.default_rng(0)
    learn = [(k, r["view"] != "none", int(r["who"], 16) % 5) for k, r in judged.items() if f"thumbs/{k}.jpg" in where]
    learn += [(k, False, int(rng.integers(5))) for k in rng.choice(sure, 4000, replace=False) if f"thumbs/{k}.jpg" in where]
    new = sorted(k for k in where if k.startswith("web/"))[SETTINGS["part"] :: SETTINGS["parts"]]
    print(len(learn), "to learn from", sum(y for _, y, _ in learn), "skulls", len(new), "new", round(time.time() - start), "s", flush=True)
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        x = many(pool, [where[f"thumbs/{k}.jpg"] for k, _, _ in learn])
        y, fold = np.array([v for _, v, _ in learn]), np.array([f for _, _, f in learn])
        held = np.zeros(len(y))
        for f in range(5):
            held[fold == f] = LogisticRegression(C=30, max_iter=3000, class_weight="balanced").fit(x[fold != f], y[fold != f]).predict_proba(x[fold == f])[:, 1]
        for t in (0.02, 0.05, 0.1, 0.2, 0.5):
            print("threshold", t, "keeps", round(float((held[y] >= t).mean()), 4), "of skulls and", round(float((held[~y] >= t).mean()), 4), "of the rest", flush=True)
        line = LogisticRegression(C=30, max_iter=3000, class_weight="balanced").fit(x, y)
        chance = line.predict_proba(many(pool, [where[k] for k in new]))[:, 1]
    with open(f"/kaggle/working/presort-{SETTINGS['part']}.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["name", "chance"])
        w.writerows((k, round(float(c), 4)) for k, c in zip(new, chance, strict=True))
    print("done", len(new), {t: int((chance >= t).sum()) for t in (0.02, 0.05, 0.1, 0.2, 0.5)}, round(time.time() - start), "s")
