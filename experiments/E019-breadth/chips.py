"""Write the encoders of the tool for a graphics chip, and check them against their ONNX files.

chips.py write NAME TUNED [NAME TUNED ...]   the trunk of the public encoder and one top for every training, into runs/weights. Prints the pins for encoders.py
chips.py check NAME ONNX PICTURE...          how alike both forms of an encoder see the same pictures, and how long they take
Run with PYTHONPATH=src .local/torch/bin/python
"""

import hashlib
import re
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from safetensors.torch import save_file

OUT, TRUNK = Path("runs/weights"), "bioclip25-trunk"


def write(*said):
    from skullbench import gpu

    base = {k: v.half().contiguous() for k, v in gpu.visual("bioclip25").state_dict().items()}
    tops = {name: torch.load(path, map_location="cpu", weights_only=True) for name, path in zip(said[::2], said[1::2], strict=True)}
    learned = set().union(*tops.values())
    first = min(int(re.search(r"resblocks\.(\d+)", k)[1]) for k in learned if "resblocks" in k)
    if any(set(t) != learned for t in tops.values()) or learned - set(base):
        raise SystemExit("The trainings changed different parts")
    files = {TRUNK: {k: v for k, v in base.items() if k not in learned}} | {f"{n}-top": {k: v.half().contiguous() for k, v in t.items()} for n, t in tops.items()}
    print("blocks from", first, "on learned")
    for name, some in files.items():
        path = OUT / f"{name}.safetensors"
        save_file(some, path)
        print(f'("{name}", "{hashlib.sha256(path.read_bytes()).hexdigest()}"),', round(path.stat().st_size / 1e6), "MB")


def check(name, onnx, *pictures):
    from skullid.chip import ChipEncoder
    from skullid.encoders import Encoder
    from skullid.outline import quickest

    ims, seen = [Image.open(p).convert("RGB") for p in pictures], []
    for made in (lambda: Encoder(onnx, OUT / f"{onnx}.onnx", 10), lambda: ChipEncoder(name, OUT, quickest())):
        start = time.time()
        encode = made()
        encode(ims[0])
        ready = time.time()
        x = np.array([encode(im) for im in ims * 3][: len(ims)])
        seen.append(x / np.linalg.norm(x, axis=1, keepdims=True))
        print("ready in", round(ready - start, 1), "s, then", round((time.time() - ready) / len(ims) / 3, 3), "s a picture")
    print(name, "against", onnx, "likeness", (seen[0] * seen[1]).sum(1).round(5))


if __name__ == "__main__":
    dict(write=write, check=check)[sys.argv[1]](*sys.argv[2:])
