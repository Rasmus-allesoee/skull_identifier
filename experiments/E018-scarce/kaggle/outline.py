"""Outlines of skulls with BiRefNet-lite, and the empty grounds of finds, on a processor machine.

Every photograph gets a soft mask, also those that later turn out unclear, with three numbers that say what it is worth. Grounds
come from finds that teach and never from development or locked finders. The most needed photographs come first, and the job
stops in time to save what it has.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

subprocess.run("pip install -q openvino onnxruntime timm kornia einops 'transformers<5' 2>&1 | tail -2", shell=True)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import ground  # noqa: E402
from skullbench.paste import chance, emptied  # noqa: E402
from skullbench.photos import Shards, index, read  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, NAME = time.time(), f"outline-{SETTINGS['part']}"
size = SETTINGS["size"]
MEAN, DEV = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def engine():
    """The network as a function of one prepared picture."""
    import openvino as ov
    import torch
    from transformers import AutoModelForImageSegmentation

    model = AutoModelForImageSegmentation.from_pretrained("ZhengPeng7/BiRefNet_lite", trust_remote_code=True).float().eval()
    if SETTINGS["engine"] == "torch":

        def run(x):
            with torch.inference_mode():
                return model(torch.from_numpy(x))[-1].numpy()

        return run

    class Last(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.model = model

        def forward(self, x):
            return self.model(x)[-1]

    net = ov.convert_model(Last().eval(), example_input=torch.zeros(1, 3, size, size), input=[1, 3, size, size])
    net = ov.Core().compile_model(net, "CPU", {"PERFORMANCE_HINT": "LATENCY"})
    return lambda x: net(x)[0]


def opened(name):
    im = Image.open(io.BytesIO(read(where[name]))).convert("RGB")
    im.thumbnail((1000, 1000))
    x = np.asarray(im.resize((size, size), Image.Resampling.BILINEAR), np.float32) / 255
    return im, ((x - MEAN) / DEV).transpose(2, 0, 1)[None].astype(np.float32)


where = index("/kaggle/input")
rows = [r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/full.csv", recursive=True)[0])) if r["name"] in where]
count, order = Counter(), []
for i in np.random.default_rng(1).permutation(len(rows)):
    r = rows[i]
    listed = r["label"] in SPECIES
    key = r["label"], r["view"], r["world"] == "finds", r["role"]
    turn = count[key]
    count[key] += 1
    most = SETTINGS["most"] if listed else SETTINGS["strangers"]
    if r["role"] == "check" or turn < most:
        # Development photographs first, then every species in turn, so a stop hits the common ones.
        order.append((0 if r["role"] == "check" else 1 + turn // 20 + (0 if listed else 2), int(i)))
listed = {r["name"] for r in rows}
blind = [n for n in sorted(where) if n.split("/")[0] in SETTINGS.get("blind", []) and n not in listed]
todo = [rows[i] for _, i in sorted(order)] + [dict(name=n, role="blind", world="", label="") for n in blind]
todo = todo[SETTINGS["part"] :: SETTINGS["parts"]]
print(len(todo), "of", len(order) + len(blind), "photographs", round(time.time() - start), "s", flush=True)
net, shards = engine(), Shards(f"/kaggle/working/{NAME}")
with open(f"/kaggle/working/{NAME}.csv", "w") as f, open(f"/kaggle/working/ground-{SETTINGS['part']}.csv", "w") as g, ThreadPoolExecutor(1) as early:
    outlines, grounds = csv.writer(f, lineterminator="\n"), csv.writer(g, lineterminator="\n")
    outlines.writerow(["name", "file", "area", "unsure", "biggest"])
    grounds.writerow(["name", "file", "red", "green", "blue", "spread"])
    coming = early.submit(opened, todo[0]["name"])
    for n, r in enumerate(todo):
        now, coming = coming, early.submit(opened, todo[n + 1]["name"]) if n + 1 < len(todo) else None
        if time.time() - start > SETTINGS["seconds"]:
            print("out of time at", n, flush=True)
            break
        try:
            im, x = now.result()
        except OSError as e:
            print(r["name"], repr(e)[:120], flush=True)
            continue
        z = 1 / (1 + np.exp(-np.asarray(net(x)).squeeze().astype(np.float32)))
        small = im.copy()
        small.thumbnail((512, 512))
        alpha = Image.fromarray((z * 255).round().astype(np.uint8)).resize(small.size, Image.Resampling.BILINEAR)
        found = ground.outline(alpha)
        held, stem = io.BytesIO(), ground.stem(r["name"])
        alpha.save(held, "PNG")
        shards.add(f"outline/{stem}.png", held.getvalue())
        outlines.writerow([r["name"], f"outline/{stem}.png", *(round(v, 4) for v in found.values())])
        if r["role"] == "teach" and r["world"] == "finds" and ground.believed(found):
            bare = emptied(np.asarray(small, np.float32), np.asarray(alpha) > 40, chance(r["name"], 7))
            if bare is not None:
                held = io.BytesIO()
                Image.fromarray(np.clip(bare, 0, 255).astype(np.uint8)).save(held, "JPEG", quality=88)
                shards.add(f"empty/{stem}.jpg", held.getvalue())
                grounds.writerow([r["name"], f"empty/{stem}.jpg", *ground.tint(small, alpha)])
        if n % 100 == 0:
            f.flush()
            print(n, "of", len(todo), round(time.time() - start), "s", flush=True)
shards.close()
print("done", round(time.time() - start), "s")
