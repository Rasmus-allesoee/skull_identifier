"""Full photographs, cropped on the skull as the identifier does it, on a processor machine.

Reads picks.csv with id, ext and host, or id and url. Keeps a crop of a stated length and where it lay.
"""

import csv
import glob
import io
import json
import os
import subprocess
import threading
import time

subprocess.run("pip install -q onnxruntime", shell=True, check=True)
from PIL import Image, ImageOps  # noqa: E402

from skullbench.photos import Shards, fetch  # noqa: E402
from skullid.crop import Masker, propose  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
masker = Masker(glob.glob("/kaggle/input/**/u2netp.onnx", recursive=True)[0])
turn = threading.Semaphore(3)  # masks at a time, two threads each


def cut(r, data):
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    with turn:
        box = propose(im, masker)
    crop = im.crop(box)
    long = max(crop.size)
    crop.thumbnail((SETTINGS["long"],) * 2, Image.Resampling.LANCZOS)
    held = io.BytesIO()
    crop.save(held, "JPEG", quality=92)
    return held.getvalue(), box, im.size, long


listed = glob.glob(f"/kaggle/input/**/{SETTINGS['picks']}", recursive=True)[0]
rows = list(csv.DictReader(open(listed)))[SETTINGS["part"] :: SETTINGS["parts"]][: SETTINGS["most"]]
print(len(rows), "photographs", flush=True)
name = f"{SETTINGS['picks'].split('.')[0]}-{SETTINGS['part']}"
out, missing = Shards(f"/kaggle/working/{name}"), []
with open(f"/kaggle/working/{name}.csv", "w") as f:
    table = csv.writer(f, lineterminator="\n")
    table.writerow(["id", "x0", "y0", "x1", "y1", "width", "height", "long"])
    for n, (r, got) in enumerate(fetch(rows, "large", cut, SETTINGS["threads"]), 1):
        if got is None:
            missing.append(r["id"])
        else:
            data, box, size, long = got
            out.add(f"crops/{r['id']}.jpg", data)
            table.writerow([r["id"], *box, *size, long])
        if n % 2000 == 0:
            print(n, len(missing), "missing", round(time.time() - start), "s", flush=True)
out.close()
open(f"/kaggle/working/{name}-missing.txt", "w").write("\n".join(missing))
print("done", len(rows) - len(missing), "kept", round(time.time() - start), "s")
