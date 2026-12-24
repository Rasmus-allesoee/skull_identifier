"""How fast BiRefNet-lite outlines a skull on a free processor machine, and what a smaller picture costs in quality."""

import glob
import io
import json
import os
import subprocess
import time

subprocess.run("pip install -q openvino onnxruntime timm kornia einops 'transformers<5' 2>&1 | tail -2", shell=True)
import csv  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench.photos import index, read  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
print(os.cpu_count(), "cores", subprocess.run("lscpu | grep -E 'Model name|Flags' | cut -c1-100; lscpu | grep -o -E 'avx512[a-z_]*|amx[a-z_0-9]*' | sort -u | tr '\\n' ' '", shell=True, capture_output=True, text=True).stdout, flush=True)
where = index("/kaggle/input")
table = [r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/full.csv", recursive=True)[0])) if r["role"] == "check" and r["world"] == "finds" and r["name"] in where]
some = [table[i]["name"] for i in np.random.default_rng(4).permutation(len(table))[: SETTINGS["many"]]]
MEAN, DEV = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def ready(im, size):
    x = np.asarray(im.resize((size, size), Image.Resampling.BILINEAR), np.float32) / 255
    return ((x - MEAN) / DEV).transpose(2, 0, 1)[None].astype(np.float32)


# How many photographs a second four workers can prepare, since training and scoring both wait for them.
from torch.utils.data import DataLoader  # noqa: E402

from skullbench import gpu  # noqa: E402
from skullbench.tune import changed  # noqa: E402

many = [r["name"] for r in table[:800]]


class Changed(gpu.Pictures):
    def __getitem__(self, i):
        with Image.open(io.BytesIO(read(self.places[i]))) as im:
            return changed(im.convert("RGB"), 224, np.random.default_rng(i))


for way, data in (("three", gpu.Pictures([where[n] for n in many], 224, gpu.three)), ("changed", Changed([where[n] for n in many]))):
    begin = time.time()
    data[0]
    print(way, "one", round((time.time() - begin) * 1000), "ms")
    begin = time.time()
    for _ in DataLoader(data, 64, num_workers=4):
        pass
    print(way, round(len(many) / (time.time() - begin)), "photographs a second with four workers", flush=True)
photos = [Image.open(io.BytesIO(read(where[n]))).convert("RGB") for n in some]
os.makedirs("/kaggle/working/masks", exist_ok=True)
kept = {}


def measure(way, run, size, many=1000):
    run(ready(photos[0], size))
    begin, out = time.time(), []
    for im in photos[:many]:
        z = 1 / (1 + np.exp(-np.asarray(run(ready(im, size))).squeeze()))
        out.append(np.asarray(Image.fromarray((z * 255).astype(np.uint8)).resize((512, 512), Image.Resampling.BILINEAR)))
    kept[way] = out
    print(way, size, round((time.time() - begin) / len(out), 2), "s each", flush=True)


from transformers import AutoModelForImageSegmentation  # noqa: E402

model = AutoModelForImageSegmentation.from_pretrained("ZhengPeng7/BiRefNet_lite", trust_remote_code=True).float().eval()
torch.set_num_threads(4)


def plain(x):
    with torch.inference_mode():
        return model(torch.from_numpy(x))[-1].numpy()


for size in (1024, 768, 512, 384):
    measure(f"torch-{size}", plain, size, 8 if size > 768 else 1000)

import openvino as ov  # noqa: E402

for size in (768, 512):
    try:
        class Last(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.model = model

            def forward(self, x):
                return self.model(x)[-1]

        net = ov.convert_model(Last().eval(), example_input=torch.zeros(1, 3, size, size), input=[1, 3, size, size])
        ready_net = ov.Core().compile_model(net, "CPU", {"PERFORMANCE_HINT": "LATENCY"})
        measure(f"openvino-{size}", lambda x, n=ready_net: n(x)[0], size)
        ov.save_model(net, f"/kaggle/working/birefnet-lite-{size}.xml")
    except Exception as e:
        print("openvino", size, repr(e)[:400], flush=True)
best = kept["torch-1024"]
for way, out in kept.items():
    pairs = [(np.logical_and(a > 127, b > 127).sum() + 1) / (np.logical_or(a > 127, b > 127).sum() + 1) for a, b in zip(best, out, strict=False)]
    print(way, "overlap with 1024", [round(float(p), 2) for p in pairs], round(float(np.median(pairs)), 3), flush=True)
ways = [w for w in ("torch-1024", "torch-768", "torch-512", "torch-384") if w in kept]
T = 170
page = Image.new("RGB", ((len(ways) + 1) * T * 2, -(-len(some) // 2) * T), "white")
for n, im in enumerate(photos):
    cells = [im] + [Image.composite(im, Image.new("RGB", im.size, (60, 110, 200)), Image.fromarray(kept[w][n]).resize(im.size)) for w in ways if n < len(kept[w])]
    for j, c in enumerate(cells):
        c = c.copy()
        c.thumbnail((T - 4, T - 4))
        page.paste(c, ((n % 2 * (len(ways) + 1) + j) * T, n // 2 * T))
page.save("/kaggle/working/outline.jpg", quality=88)
