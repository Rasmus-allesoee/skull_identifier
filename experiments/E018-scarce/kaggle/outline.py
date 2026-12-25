"""Outlines of skulls by a vote of three models, and the empty grounds of finds. On graphics cards, or slowly on processors.

BiRefNet general and BiRefNet dynamic follow the edge, and SAM 2.1 outlines what Grounding DINO finds for the words "an animal skull". Every pixel
gets the middle one of the three answers, so a glove that one model keeps or a snout that one loses does not count. agree is how well the second best
model overlaps with the vote. SAM is slow and changes nothing where the other two agree, so it is only asked where they overlap by less than SAME. The
most needed photographs come first and the job stops in time to save what it has.
"""

import csv
import glob
import io
import json
import os
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

SETTINGS = json.loads(os.environ["JOB"])
if "CARD" not in os.environ:
    subprocess.run("pip install -q timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import ground  # noqa: E402
from skullbench.paste import chance, emptied  # noqa: E402
from skullbench.photos import Shards, index, read  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

SAME = 0.95
start = time.time()
cards = torch.cuda.device_count()
if cards and "CARD" not in os.environ:  # one process for every card
    runs = []
    for i in range(cards):
        mine = dict(CARD=str(i), CARDS=str(cards), CUDA_VISIBLE_DEVICES=str(i))
        runs.append(subprocess.Popen([sys.executable, os.path.abspath(sys.argv[0])], env=os.environ | mine))
        time.sleep(15)  # each one unpacks the code first
    sys.exit(max(r.wait() for r in runs))
card, many = int(os.environ.get("CARD", 0)), int(os.environ.get("CARDS", 1))
part, parts = SETTINGS["part"] * many + card, SETTINGS["parts"] * many
fast = cards > 0
here, kind = torch.device("cuda" if fast else "cpu"), torch.float16 if fast else torch.float32
say = lambda *a: print(f"[{part}]", round(time.time() - start), "s", *a, flush=True)  # noqa: E731
MEAN, DEV = (torch.tensor(v, device=here).view(1, 3, 1, 1) for v in ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]))


def ready(im, size):
    way = Image.Resampling.LANCZOS if max(size) < max(im.size) else Image.Resampling.BICUBIC
    x = torch.from_numpy(np.asarray(im.resize(size, way)).copy()).to(here)
    return ((x.permute(2, 0, 1)[None].float() / 255 - MEAN) / DEV).to(kind)


def birefnet(name, square):
    from transformers import AutoModelForImageSegmentation

    model = AutoModelForImageSegmentation.from_pretrained(f"ZhengPeng7/{name}", trust_remote_code=True).to(here, kind).eval()

    def run(im):
        w, h = im.size
        k = 1024 / max(w, h)
        size = (1024, 1024) if square else tuple(max(round(v * k / 32), 1) * 32 for v in (w, h))
        with torch.inference_mode():
            z = model(ready(im, size))[-1].float().sigmoid()
        return F.interpolate(z, (h, w), mode="bilinear", align_corners=False)[0, 0].cpu().numpy()

    return run


def words(name="IDEA-Research/grounding-dino-base", outline="facebook/sam2.1-hiera-large"):
    from transformers import (
        AutoModelForZeroShotObjectDetection,
        AutoProcessor,
        Sam2Model,
        Sam2Processor,
    )

    finder, reader = AutoModelForZeroShotObjectDetection.from_pretrained(name).to(here).eval(), AutoProcessor.from_pretrained(name)
    cutter, cut = Sam2Model.from_pretrained(outline).to(here).eval(), Sam2Processor.from_pretrained(outline)
    half = {"finder": fast, "cutter": fast}  # half precision on a card, unless it changes what is found

    def boxed(im, quick):
        x = reader(images=im, text="an animal skull.", return_tensors="pt").to(here)
        with torch.inference_mode(), torch.autocast(here.type, torch.float16, quick):
            found = finder(**x)
        found.logits, found.pred_boxes = found.logits.float(), found.pred_boxes.float()
        found = reader.post_process_grounded_object_detection(found, x["input_ids"], threshold=0.2, text_threshold=0.2, target_sizes=[im.size[::-1]])[0]
        return found["boxes"][found["scores"].argmax()].tolist() if len(found["boxes"]) else [0, 0, *im.size]

    def drawn(im, box, quick):
        x = cut(images=im, input_boxes=[[box]], return_tensors="pt").to(here)
        with torch.inference_mode(), torch.autocast(here.type, torch.float16, quick):
            out = cutter(**x, multimask_output=False)
        z = cut.post_process_masks(out.pred_masks.float().cpu(), x["original_sizes"].cpu(), binarize=False)[0]
        return z.reshape(-1, *z.shape[-2:])[0].sigmoid().numpy()

    def rehearse(some):
        """Keep half precision only if it finds the same boxes and draws the same masks on a few photographs."""
        for name, slow, quick in (
            ("finder", lambda im: np.array(boxed(im, False)), lambda im: np.array(boxed(im, True))),
            ("cutter", lambda im: drawn(im, boxed(im, False), False), lambda im: drawn(im, boxed(im, False), True)),
        ):
            try:
                gaps = [np.abs(slow(im) - quick(im)).mean() for im in some]
                half[name] = bool(np.nanmax(gaps) < (4 if name == "finder" else 0.01)) and not np.isnan(gaps).any()
                say(name, "half precision differs by", np.round(gaps, 3).tolist(), "used" if half[name] else "not used")
            except Exception as e:
                half[name] = False
                say(name, "half precision fails", repr(e)[:200])

    run = lambda im: drawn(im, boxed(im, half["finder"]), half["cutter"])  # noqa: E731
    run.rehearse = rehearse
    return run


def opened(name):
    im = Image.open(io.BytesIO(read(where[name]))).convert("RGB")
    im.thumbnail((1024, 1024))
    return im


def overlap(a, b):
    a, b = a > 0.5, b > 0.5
    return float((a & b).sum() / max((a | b).sum(), 1))


where = index("/kaggle/input")
done = {r["name"] for p in glob.glob("/kaggle/input/**/outline-[0-9]*.csv", recursive=True) for r in csv.DictReader(open(p))}
rows = [r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/full.csv", recursive=True)[0])) if r["name"] in where]
finds = Counter(r["label"] for r in rows if r["role"] == "teach" and r["world"] == "finds")
count, order = Counter(), []
for i in np.random.default_rng(1).permutation(len(rows)):
    r = rows[i]
    listed, key = r["label"] in SPECIES, (r["label"], r["view"], r["world"] == "finds", r["role"])
    turn, count[key] = count[key], count[key] + 1
    if r["role"] == "check" or turn < (SETTINGS["most"] if listed else SETTINGS["strangers"]):
        # Finds of listed species that are tested, then the scarce species, then all others in turn, so that a stop hits the common ones.
        first = 0 if r["role"] == "check" and listed else 1 if listed and finds[r["label"]] < 60 else 2 + turn // 20 + (0 if listed else 2)
        order.append((first, int(i)))
listed = {r["name"] for r in rows}
blind = [n for n in sorted(where) if n.split("/")[0] in SETTINGS.get("blind", []) and n not in listed]
trial = [n for n in sorted(where) if n.startswith("pictures/drawn-")]  # the pictures with a known outline, to see that nothing changed
todo = [dict(name=n, role="trial", world="") for n in trial] + [rows[i] for _, i in sorted(order)] + [dict(name=n, role="blind", world="") for n in blind]
wanted = len(todo)
todo = [r for r in todo if r["name"] not in done][part::parts]
say(sys.argv[0], len(todo), "of", wanted, "photographs,", len(done), "done before")
models = [birefnet("BiRefNet", True), birefnet("BiRefNet_dynamic", False), words()]
if fast and todo:
    models[2].rehearse([opened(r["name"]) for r in todo[:6]])
say("models ready")
asked, spent, shards = 0, np.zeros(len(models)), Shards(f"/kaggle/working/outline-{part}")
with open(f"/kaggle/working/outline-{part}.csv", "w") as f, open(f"/kaggle/working/ground-{part}.csv", "w") as g, ThreadPoolExecutor(1) as early:
    outlines, grounds = csv.writer(f, lineterminator="\n"), csv.writer(g, lineterminator="\n")
    outlines.writerow(["name", "file", "area", "unsure", "biggest", "agree", "least"])
    grounds.writerow(["name", "file", "red", "green", "blue", "spread"])
    coming = early.submit(opened, todo[0]["name"]) if todo else None
    for n, r in enumerate(todo):
        now, coming = coming, early.submit(opened, todo[n + 1]["name"]) if n + 1 < len(todo) else None
        if time.time() - start > SETTINGS["seconds"]:
            say("out of time at", n)
            break
        try:
            im, found = now.result(), []
            for k, m in enumerate(models):
                if k == 2 and overlap(*found) >= SAME:
                    break
                t = time.time()
                found.append(m(im))
                spent[k] += time.time() - t
            asked += len(found) == 3
        except Exception as e:  # one odd photograph must not stop the rest
            say(r["name"], repr(e)[:200])
            continue
        vote = np.median(found, 0)  # of two, this is their mean
        near = sorted(overlap(m, vote) for m in found)
        small = im.copy()
        if r["role"] != "trial":
            small.thumbnail((640, 640))
        alpha = Image.fromarray((vote * 255).round().clip(0, 255).astype(np.uint8)).resize(small.size, Image.Resampling.BOX)
        worth, held, stem = ground.outline(alpha), io.BytesIO(), ground.stem(r["name"])
        alpha.save(held, "PNG")
        shards.add(f"outline/{stem}.png", held.getvalue())
        row = dict(name=r["name"], file=f"outline/{stem}.png", **{k: round(v, 4) for k, v in worth.items()}, agree=round(near[-2], 4), least=round(near[0], 4))
        outlines.writerow(row.values())
        if r["role"] == "teach" and r["world"] == "finds" and ground.believed(row):
            bare = emptied(np.asarray(small, np.float32), np.asarray(alpha) > 40, chance(r["name"], 7))
            if bare is not None:
                held = io.BytesIO()
                Image.fromarray(np.clip(bare, 0, 255).astype(np.uint8)).save(held, "JPEG", quality=88)
                shards.add(f"empty/{stem}.jpg", held.getvalue())
                grounds.writerow([r["name"], f"empty/{stem}.jpg", *ground.tint(small, alpha)])
        if n % 50 == 0:
            f.flush()
            say(n, "of", len(todo), "seconds for each model", (spent / (n + 1)).round(2).tolist(), "third asked", asked)
shards.close()
say("done")
