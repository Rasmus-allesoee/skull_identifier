"""Write a tuned encoder as one ONNX file that the identifier can read, and compare it with the original on real photographs.

Weights are stored in half precision, so the file stays below the two gigabytes that ONNX allows and a processor widens them when it loads.
A smaller file with weights of eight bits is made beside it, to see what that costs.
"""

import csv
import glob
import hashlib
import json
import os
import subprocess
import time

import numpy as np

subprocess.run("pip install -q open_clip_torch onnx onnxruntime onnxscript", shell=True, check=True)
import io  # noqa: E402

import onnx  # noqa: E402
import onnxruntime as ort  # noqa: E402
import torch  # noqa: E402
from onnx import TensorProto, helper, numpy_helper  # noqa: E402
from onnxruntime.quantization import QuantType, quantize_dynamic  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import gpu  # noqa: E402
from skullbench.photos import index, read  # noqa: E402
from skullbench.tune import tuned  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
size, name = SETTINGS["size"], SETTINGS["name"]
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
path = [p for p in glob.glob("/kaggle/input/**/tuned.pt", recursive=True) if f"/skull-{SETTINGS['run']}/" in p][0]
visual = tuned(gpu.visual(SETTINGS["encoder"], size), path, 1.0).eval()
say("loaded")
os.makedirs("/tmp/wide", exist_ok=True)
with torch.inference_mode():
    torch.onnx.export(
        visual, torch.zeros(1, 3, size, size), "/tmp/wide/model.onnx", input_names=["pixels"], output_names=["vector"],
        dynamic_axes=dict(pixels={0: "n"}, vector={0: "n"}), opset_version=17, dynamo=False,
    )  # fmt: skip
say("exported")
model = onnx.load("/tmp/wide/model.onnx")
# Only the weights are stored in half precision. A cast in front of each brings them back, so every step still runs in full.
casts = []
for w in model.graph.initializer:
    if w.data_type == TensorProto.FLOAT and np.prod(w.dims) > 1000:
        values = numpy_helper.to_array(w).astype(np.float16)
        casts.append(helper.make_node("Cast", [w.name + "_half"], [w.name], to=TensorProto.FLOAT, name=w.name + "_widen"))
        w.CopyFrom(numpy_helper.from_array(values, w.name + "_half"))
nodes = [*casts, *model.graph.node]
del model.graph.node[:]
model.graph.node.extend(nodes)
out = f"/kaggle/working/{name}.onnx"
onnx.save(model, out)
del model
say(len(casts), "weights narrowed")
say("half precision", os.path.getsize(out) // 10**6, "MB")
small = f"/kaggle/working/{name}-int8.onnx"
try:
    quantize_dynamic("/tmp/wide/model.onnx", small, weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul", "Gemm"],
                     per_channel=SETTINGS.get("columns", False), use_external_data_format=False)  # fmt: skip
    say("eight bits", os.path.getsize(small) // 10**6, "MB")
except Exception as e:  # noqa: BLE001
    say("eight bits failed", repr(e)[:300])
    small = None

where = index("/kaggle/input")
rows = [r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/teach.csv", recursive=True)[0])) if r["name"] in where and r["role"] == "check"]
rows = rows[:: len(rows) // SETTINGS["photos"]]
pixels = []
for r in rows:
    with Image.open(io.BytesIO(read(where[r["name"]]))) as im:
        pixels.append(gpu.square(im.convert("RGB"), size))
x = gpu.scaled(torch.from_numpy(np.stack(pixels)), SETTINGS["encoder"], "cpu")
unit = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)  # noqa: E731
with torch.inference_mode():
    truth = unit(np.concatenate([visual(v[None]).numpy() for v in x]))
say("described by torch")
for file in filter(None, (out, small)):
    session = ort.InferenceSession(file, providers=["CPUExecutionProvider"])
    begun = time.time()
    found = unit(np.concatenate([session.run(None, {"pixels": v[None].numpy()})[0] for v in x]))
    near = (found * truth).sum(1)
    with open(file, "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    say(os.path.basename(file), "cosine lowest", near.min().round(5), "mean", near.mean().round(5), "seconds each", round((time.time() - begun) / len(x), 2), sha)
    del session
