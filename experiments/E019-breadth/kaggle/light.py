"""Does the identifier name skulls as well when its encoder counts with eight bits? On the owner's Mac that makes it six times as fast and takes half the memory.

Writes a development encoder of E018 as ONNX with weights of eight bits, one scale for each matrix or one for each of its columns. The way that comes closer to the full
encoder on a few skulls then describes the development finds in an order drawn by lot, until the time is up. thin.py names them at home with the layers that were
learned from full vectors, since nothing else changes in the tool. Free processors are enough.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time

import numpy as np

subprocess.run("pip install -q open_clip_torch onnx onnxruntime onnxscript 2>&1 | tail -1", shell=True)
import onnxruntime as ort  # noqa: E402
import torch  # noqa: E402
from onnxruntime.quantization import QuantType, quantize_dynamic  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import gpu, ground  # noqa: E402
from skullbench.photos import index, read  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, run, grey = time.time(), SETTINGS["run"], SETTINGS["grey"]
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
of_run = lambda name: next(p for p in find(name) if f"/skull-{run}/" in p)  # noqa: E731
flags = open("/proc/cpuinfo").read()
say(os.cpu_count(), "processors", [f for f in ("avx2", "avx512f", "avx512_vnni", "amx_int8") if f in flags], flags.split("model name")[1].split("\n")[0])

held, where = json.load(open(of_run("names.json"))), index("/kaggle/input")
names = [n for n, r in zip(held["names"], held["rows"], strict=True) if r["role"] == "check" and r["world"] == "finds" and n in where]
names = [names[i] for i in np.random.default_rng(41).permutation(len(names))]
masks = {r["name"]: where[r["file"]] for p in find("outline-[0-9]*.csv") for r in csv.DictReader(open(p)) if ground.usable(r) and r["file"] in where}
say(len(names), "finds,", sum(n in masks for n in names), "outlined")


def pictures(name):
    """The six pictures of a find, three with its ground and three without, as the encoder wants them."""
    alpha = Image.open(io.BytesIO(read(masks[name]))).convert("L") if name in masks else None
    with Image.open(io.BytesIO(read(where[name]))) as im:
        im = im.convert("RGB")
        some = [x for alone in (False, True) for x in Look(alone, grey)(im, alpha)]
    return gpu.scaled(torch.from_numpy(np.stack([gpu.square(x, 224) for x in some])), "bioclip25", "cpu")


visual = tuned(gpu.visual("bioclip25", 224), of_run("tuned.pt"), 1.0).eval()
few = [pictures(n) for n in names[: SETTINGS["few"]]]
with torch.inference_mode():
    truth = unit(np.concatenate([visual(x).numpy() for x in few]))
    say("described", len(few), "by torch")
    os.makedirs("/tmp/wide", exist_ok=True)
    torch.onnx.export(
        visual, torch.zeros(1, 3, 224, 224), "/tmp/wide/model.onnx", input_names=["pixels"], output_names=["vector"],
        dynamic_axes=dict(pixels={0: "n"}, vector={0: "n"}), opset_version=17, dynamo=False,
    )  # fmt: skip
del visual
best = None
for way, how in dict(matrix={}, column=dict(per_channel=True)).items():
    file = f"/tmp/{way}.onnx"
    quantize_dynamic("/tmp/wide/model.onnx", file, weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul", "Gemm"], **how)
    session = ort.InferenceSession(file, providers=["CPUExecutionProvider"])
    begun = time.time()
    near = (unit(np.concatenate([session.run(None, {"pixels": x.numpy()})[0] for x in few])) * truth).sum(1)
    speed = (time.time() - begun) / len(truth)
    say(
        "SAID",
        way,
        os.path.getsize(file) // 10**6,
        "MB, cosine lowest",
        near.min().round(4),
        "mean",
        near.mean().round(4),
        "seconds a picture",
        round(speed, 2),
    )
    if best is None or near.mean() > best[0]:
        best = near.mean(), way, session
say(best[1], "goes on")
out = []
for n in names:
    x = unit(best[2].run(None, {"pixels": pictures(n).numpy()})[0].astype(np.float32))
    out.append([unit(p[0] + 0.5 * p[1:].sum(0)) for p in (x[:3], x[3:])])
    if len(out) in (10, 50) or len(out) % 200 == 0:
        say(len(out), "of", len(names))
    if time.time() - start > SETTINGS["seconds"]:
        say("out of time")
        break
np.savez_compressed("/kaggle/working/light.npz", names=np.array(names[: len(out)]), vectors=np.array(out, np.float16), way=best[1])
say("done", len(out))
