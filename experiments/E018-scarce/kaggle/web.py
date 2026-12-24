"""Photographs from many websites, each asked slowly and only when its robots.txt allows it, on a processor machine.

Reads a table with id and url. Keeps every picture at a stated size and says what happened to the others. With crop it cuts out the skull
as the identifier does and notes where it lay.
"""

import csv
import glob
import io
import json
import os
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps

from skullaudit.robots import AGENT, Rules, owner, text_of
from skullbench.photos import CONTACT, Shards

SETTINGS = json.loads(os.environ["JOB"])
masker, turn, boxes = None, threading.Semaphore(3), []
if SETTINGS.get("crop"):
    subprocess.run("pip install -q onnxruntime", shell=True, check=True)
    import numpy as np

    from skullbench.cards import cranium, on_green
    from skullid.crop import Masker, propose
    from skullid.encoders import Encoder

    find = lambda name: glob.glob(f"/kaggle/input/**/{name}", recursive=True)[0]  # noqa: E731
    encoder, picker = Encoder("dinov2-s", find("dinov2-s.onnx"), 2), dict(np.load(find("picker.npz")))

    masker = Masker(glob.glob("/kaggle/input/**/u2netp.onnx", recursive=True)[0])
Image.MAX_IMAGE_PIXELS = 200_000_000
start = time.time()
rows = list(csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['table']}", recursive=True)[0])))
hosts = {}
for r in rows:
    hosts.setdefault(urlparse(r["url"]).netloc.lower(), []).append(r)
lanes = SETTINGS.get("lanes", {})  # large picture hosts carry several requests at a time
queues = [(h, v[i :: lanes.get(h, 1)]) for h, v in hosts.items() for i in range(lanes.get(h, 1))]
queues = sorted(queues, key=lambda q: -len(q[1]))
queues = [q for q in queues if list(hosts).index(q[0]) % SETTINGS["parts"] == SETTINGS["part"]]
print(sum(len(v) for _, v in queues), "pictures on", len(queues), "hosts", flush=True)
name = SETTINGS["table"].split(".")[0] + f"-{SETTINGS['part']}"
out, lock, said, count = Shards(f"/kaggle/working/{name}"), threading.Lock(), [], Counter()


def without_name(im):
    """Skull Base prints the English name in the upper left corner. It is painted over before anything is cut out."""
    im = im.copy()
    im.paste(im.getpixel((im.width // 2, 3)), (0, 0, im.width // 2, int(0.075 * im.height)))
    return im


def small(data, r):
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    if min(im.size) < SETTINGS["least"]:
        return None
    if masker:
        size = im.size
        if "skullbase" in r["url"]:
            im = without_name(im)
        with turn:
            # Beside a card the skull is picked out and the rest is painted over. Unsure ones are marked for the eye.
            picked = cranium(im, encoder, picker) if r.get("card") == "1" else None
            box = picked[1] if picked else (on_green(im) or [0, 0, *size]) if "beaty.b-cdn" in r["url"] else propose(im, masker)
        boxes.append((r["id"], *box, *size, round(picked[2], 3) if picked else ""))
        im = picked[0] if picked else im.crop(box)
    im.thumbnail((SETTINGS["long"],) * 2, Image.Resampling.LANCZOS)
    held = io.BytesIO()
    im.save(held, "JPEG", quality=SETTINGS.get("quality", 90))
    return held.getvalue()


def visit(queue):
    """All pictures of one host, one after the other."""
    host, mine = queue
    here = Rules(text_of(host))
    site = owner(host)
    above = Rules(text_of(site)) if site else None
    web, bad, begun = requests.Session(), 0, time.time()
    for r in mine:
        why = "kept"
        if not here.may(r["url"]) or (above and (above.training or above.named or not above.may(f"https://{site}/itm/1"))):
            why = "refused by robots.txt"
        elif bad >= 12 or time.time() - begun > SETTINGS["seconds"]:
            why = "host gave up on"
        else:
            try:
                got = web.get(r["url"], timeout=25, headers={"User-Agent": CONTACT if "wikimedia" in host else AGENT})
                if got.status_code == 200:
                    data = small(got.content, r)
                    why, bad = ("kept", 0) if data else ("too small", 0)
                    if data:
                        with lock:
                            out.add(f"web/{r['id']}.jpg", data)
                else:
                    why, bad = str(got.status_code), bad + 1
                    if got.status_code in (429, 503):
                        time.sleep(min(float(got.headers.get("retry-after", 30) or 30), 120))
            except Exception as e:  # dead hosts and broken files are common on old lists
                why, bad = type(e).__name__, bad + 1
            time.sleep(max(here.wait, SETTINGS["gap"]))
        with lock:
            count[why] += 1
            said.append((r["id"], host, why))
            if len(said) % 2000 == 0:
                print(len(said), count.most_common(6), round(time.time() - start), "s", flush=True)


with ThreadPoolExecutor(SETTINGS["threads"]) as pool:
    list(pool.map(visit, queues))
out.close()
with open(f"/kaggle/working/{name}-said.csv", "w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "host", "why"])
    w.writerows(said)
if masker:
    with open(f"/kaggle/working/{name}-boxes.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "x0", "y0", "x1", "y1", "width", "height", "chance"])
        w.writerows(boxes)
print("done", len(said), count.most_common(), round(time.time() - start), "s")
