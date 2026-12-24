"""How much does the ground decide? The same finds with their own ground, another finder's, none at all, and the ground without its skull.

Nothing but the ground changes. The skull keeps its place, size, colour and light. The encoder is that of E017 before it saw these finders, and so is
the naming layer.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

subprocess.run("pip install -q open_clip_torch onnxruntime", shell=True, check=True)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench.paste import chance, emptied, lifted, seat  # noqa: E402
from skullbench.photos import index, read  # noqa: E402
from skullid.crop import Masker  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
WAYS = ("own", "other", "grey", "black", "ground alone")
where = index("/kaggle/input")
table = list(csv.DictReader(open(glob.glob("/kaggle/input/**/gap.csv", recursive=True)[0])))
spent = [r for r in table if r["role"] == "check" and r["world"] == "finds" and r["label"] in SPECIES and r["name"].split("/")[0] in SETTINGS["sets"] and r["name"] in where and r["label"] not in SETTINGS.get("without", [])]
grounds = [r["name"] for r in table if r["role"] == "teach" and r["world"] == "finds" and r["reviewed"] == "1" and r["name"] in where]
masker = None


def opened(name, most=640):
    im = Image.open(io.BytesIO(read(where[name]))).convert("RGB")
    im.thumbnail((most, most))
    return im


def made(name):
    """Five versions of one find, or nothing when its outline is unclear."""
    global masker
    masker = masker or Masker(glob.glob("/kaggle/input/**/u2netp.onnx", recursive=True)[0])
    rng, im = chance(name, 5), opened(name)
    alpha = lifted(im, masker)
    if alpha is None:
        return name, None
    bare = emptied(np.asarray(im, np.float32), np.asarray(alpha) > 40, rng)
    for _ in range(12):
        g = opened(grounds[rng.integers(len(grounds))])
        mask = seat(g, masker)
        other = emptied(np.asarray(g, np.float32), mask, rng) if mask is not None else None
        if other is not None:
            break
    if bare is None or other is None:
        return name, None
    as_image = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))  # noqa: E731
    under = {"other": as_image(other).resize(im.size), "grey": Image.new("RGB", im.size, (128,) * 3), "black": Image.new("RGB", im.size)}
    out = {"own": im, "ground alone": as_image(bare)} | {k: Image.composite(im, g, alpha) for k, g in under.items()}
    folder = "/tmp/ways/" + name.replace("/", "_").rsplit(".", 1)[0]
    os.makedirs(folder, exist_ok=True)
    places = []
    for way in WAYS:
        places.append(f"{folder}/{way.replace(' ', '-')}.jpg")
        out[way].save(places[-1], quality=95)
    return name, places


if __name__ == "__main__":
    count, some = Counter(), []
    for i in np.random.default_rng(1).permutation(len(spent)):
        if count[spent[i]["label"]] < SETTINGS["most"]:
            count[spent[i]["label"]] += 1
            some.append(spent[i])
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        done = {n: p for n, p in pool.map(made, [r["name"] for r in some], chunksize=4) if p}
    some = [r for r in some if r["name"] in done]
    print(len(some), "finds with a clear outline", round(time.time() - start), "s", flush=True)
    if not SETTINGS["runs"]:  # only the pictures are wanted, so that a training can look at them itself
        from skullbench.ground import stem
        from skullbench.photos import Shards

        shards = Shards("/kaggle/working/ways")
        for r in some:
            for way, p in zip(WAYS, done[r["name"]], strict=True):
                shards.add(f"ways/{stem(r['name'])}-{way.split()[-1]}.jpg", open(p, "rb").read())
        shards.close()
        raise SystemExit
    from skullbench import gpu, wide
    from skullbench.tune import tuned

    for folder in SETTINGS["runs"]:
        run = os.path.dirname([p for p in glob.glob("/kaggle/input/**/tuned.pt", recursive=True) if f"/{folder}/" in p][0])
        known = {r["name"]: r for r in table}
        names = json.load(open(f"{run}/names.json"))
        there = [i for i, n in enumerate(names) if n in known and known[n]["role"] == "teach"]
        x, rows = np.load(f"{run}/tuned-1.0.npy")[there].astype(np.float32), [known[names[i]] for i in there]
        column = lambda k, rows=rows: np.array([r[k] for r in rows])  # noqa: E731
        fitted = wide.fit(x, column("label"), column("view"), column("world"), column("trust").astype(float), **SETTINGS.get("fit", {}))
        listed = sorted(SPECIES)
        visual = tuned(gpu.visual("bioclip25", 224), f"{run}/tuned.pt", 1.0)
        y = gpu.embed("bioclip25", visual, [(p, 0, os.path.getsize(p)) for r in some for p in done[r["name"]]], 224, gpu.three, 32, say=20).astype(np.float32)
        y /= np.linalg.norm(y, axis=-1, keepdims=True).clip(1e-6)
        y = y[:, 0] + 0.5 * y[:, 1:].sum(1)
        found, _ = wide.named(fitted, wide.scores(fitted, y), listed)
        guess = np.array(listed)[found.argmax(1)].reshape(len(some), len(WAYS))
        truth = np.array([r["label"] for r in some])
        for j, way in enumerate(WAYS):
            each = [np.mean(guess[truth == k, j] == k) for k in np.unique(truth) if (truth == k).sum() >= 5]
            print(f"{folder:18} {way:14} right {int((guess[:, j] == truth).sum())}/{len(truth)} mean species {np.mean(each):.3f} same answer as with its own ground {np.mean(guess[:, j] == guess[:, 0]):.3f}", flush=True)
        print(folder, "ground alone says", Counter(guess[:, 4].tolist()).most_common(6))
        np.savez(f"/kaggle/working/{folder}.npz", guess=guess, truth=truth, name=np.array([r["name"] for r in some]), ways=np.array(WAYS))
    page = Image.new("RGB", (len(WAYS) * 3 * 150, 8 * 150), "white")
    for n, r in enumerate(some[:24]):
        for j, p in enumerate(done[r["name"]]):
            im = Image.open(p)
            im.thumbnail((146, 146))
            page.paste(im, ((n % 3 * len(WAYS) + j) * 150, n // 3 * 150))
    page.save("/kaggle/working/ground.jpg", quality=85)
    print("done", round(time.time() - start), "s")
