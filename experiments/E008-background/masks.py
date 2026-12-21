"""Generate masks from unannotated RGB crops locally with two CPU threads."""

import hashlib
import json
import resource
import signal
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path("runs/E008")
HERE = Path(__file__).resolve().parent
MODELS = {
    "u2net": "8d10d2f3bb75ae3b6d527c77944fc5e7dcd94b29809d47a739a7a728a912b491",
    "u2netp": "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8",
    "lite": "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333",
}


def session(name):
    if name == "colour":
        return None
    import onnxruntime as rt

    path = OUT / (name + ".onnx")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != MODELS[name]:
            raise ValueError("Weight mismatch")
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.enable_cpu_mem_arena = False
    return rt.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])


def mask(name, model, im):
    if name == "colour":
        r, g, b = np.asarray(im, dtype=np.int16).transpose(2, 0, 1)
        return Image.fromarray(((r > 48) & (r >= b - 5) & (g > 30)).astype("uint8") * 255)
    lite = name == "lite"
    size = 1024 if lite else 320
    a = np.asarray(
        im.resize(
            (size, size), Image.Resampling.BILINEAR if lite else Image.Resampling.LANCZOS
        ),
        dtype=np.float32,
    )
    a /= 255 if lite else max(float(a.max()), 1)
    a -= [0.485, 0.456, 0.406]
    a /= [0.229, 0.224, 0.225]
    z = model.run(
        None, {model.get_inputs()[0].name: np.ascontiguousarray(a.transpose(2, 0, 1)[None])}
    )[0][0, 0]
    if not np.isfinite(z).all() or np.ptp(z) == 0:
        return Image.new("L", im.size)
    if lite:
        z = 1 / (1 + np.exp(-np.clip(z, -60, 60)))
    else:
        z = (z - z.min()) / np.ptp(z)
    return Image.fromarray((z * 255).round().astype("uint8")).resize(
        im.size, Image.Resampling.BILINEAR
    )


def rss():
    return resource.getrusage(0).ru_maxrss / (1024**2 if sys.platform == "darwin" else 1024)


def generate(name, images, folder):
    start = time.monotonic()
    model = session(name)
    setup = time.monotonic() - start
    folder.mkdir(exist_ok=True, parents=True)
    stats = []
    for key, im in images.items():
        start = time.monotonic()
        result = mask(name, model, im)
        elapsed = time.monotonic() - start
        result.save(folder / (key + ".png"))
        stats.append(dict(key=key, seconds=round(elapsed, 4), peak_mib=round(rss(), 1)))
        print(name, stats[-1], flush=True)
        (folder / "timing.json").write_text(json.dumps(dict(setup=setup, stats=stats)))
        if rss() > 3072 or sum(r["seconds"] for r in stats) > 10 * len(stats):
            raise RuntimeError("Resource budget reached")


if __name__ == "__main__":
    signal.alarm(90)
    name = sys.argv[1]
    images = {
        k: Image.open(f"runs/E005/{k}.png").convert("RGB")
        for k in ("01", "04", "05", "11", "15", "31")
    }
    generate(name, images, OUT / "dev" / name)
