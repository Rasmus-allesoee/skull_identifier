"""Several outline models on the same pictures, with the time each takes. Scores and sheets are made afterwards on the Mac.

BiRefNet runs as it was trained, general and lite at 1024 x 1024 and dynamic at any size with the shape of the picture kept. Grounding
DINO finds the skull by the words and SAM 2.1 outlines what is in its box. InSPyReNet is an older rival.
"""

import glob
import json
import os
import subprocess
import time
from pathlib import Path

subprocess.run("pip install -q timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from PIL import Image  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, fast = time.time(), torch.cuda.is_available()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
here, kind = torch.device("cuda" if fast else "cpu"), torch.float16 if fast else torch.float32
paths = sorted(glob.glob("/kaggle/input/**/pictures/*.jpg", recursive=True))[:: SETTINGS.get("every", 1)]
photos = {Path(p).stem: Image.open(p).convert("RGB") for p in paths}
MEAN, DEV = (torch.tensor(v, device=here).view(1, 3, 1, 1) for v in ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]))
say(len(photos), "pictures", torch.__version__)


def ready(im, size):
    x = torch.from_numpy(np.asarray(im.resize(size, Image.Resampling.LANCZOS if max(size) < max(im.size) else Image.Resampling.BICUBIC)).copy())
    return ((x.to(here).permute(2, 0, 1)[None].float() / 255 - MEAN) / DEV).to(kind)


def birefnet(name, way):
    from transformers import AutoModelForImageSegmentation

    model = AutoModelForImageSegmentation.from_pretrained(f"ZhengPeng7/{name}", trust_remote_code=True).to(here, kind).eval()

    def run(im):
        w, h = im.size
        if way[0] == "square":
            x = ready(im, (way[1], way[1]))
        else:  # the long side of the picture at this many pixels, its shape kept
            k = way[1] / max(w, h) if way[1] else 1
            a, b = (max(round(v * k / 32), 1) * 32 for v in (w, h))
            x = ready(im, (a, b))
        with torch.inference_mode():
            z = model(x)[-1].float().sigmoid()
        return F.interpolate(z, (h, w), mode="bilinear", align_corners=False)[0, 0]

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

    def run(im):
        x = reader(images=im, text="an animal skull.", return_tensors="pt").to(here)
        with torch.inference_mode():
            found = reader.post_process_grounded_object_detection(finder(**x), x["input_ids"], threshold=0.2, text_threshold=0.2, target_sizes=[im.size[::-1]])[0]
        box = found["boxes"][found["scores"].argmax()].tolist() if len(found["boxes"]) else [0, 0, *im.size]
        x = cut(images=im, input_boxes=[[box]], return_tensors="pt").to(here)
        with torch.inference_mode():
            out = cutter(**x, multimask_output=False)
        z = cut.post_process_masks(out.pred_masks.float().cpu(), x["original_sizes"].cpu(), binarize=False)[0]
        return z.reshape(-1, *z.shape[-2:])[0].sigmoid()

    return run


def inspyrenet():
    subprocess.run("pip install -q --no-deps transparent-background easydict albumentations albucore flet 2>&1 | tail -1", shell=True)
    from transparent_background import Remover

    tool = Remover(mode="base", device="cuda" if fast else "cpu")
    return lambda im: torch.from_numpy(np.asarray(tool.process(im, type="map").convert("L")).copy()).float() / 255


MODELS = {
    "lite-1024": lambda: birefnet("BiRefNet_lite", ("square", 1024)),
    "general-1024": lambda: birefnet("BiRefNet", ("square", 1024)),
    "dynamic-own": lambda: birefnet("BiRefNet_dynamic", ("shape", 0)),
    "dynamic-1024": lambda: birefnet("BiRefNet_dynamic", ("shape", 1024)),
    "dynamic-1536": lambda: birefnet("BiRefNet_dynamic", ("shape", 1536)),
    "hr-1536": lambda: birefnet("BiRefNet_HR", ("square", 1536)),
    "words-sam": words,
    "inspyrenet": inspyrenet,
}
took = {}
for way in SETTINGS["models"]:
    if time.time() - start > SETTINGS.get("seconds", 1e9):
        say("no time for", way)
        continue
    try:
        run = MODELS[way]()
        run(next(iter(photos.values())))
        say(way, "ready")
        folder, begin = Path(f"/kaggle/working/{way}"), time.time()
        folder.mkdir()
        spent = 0.0
        for n, im in photos.items():
            t = time.time()
            z = (run(im).cpu().numpy() * 255).round().clip(0, 255).astype(np.uint8)
            spent += time.time() - t
            Image.fromarray(z).save(folder / f"{n}.png")
        took[way] = spent / len(photos)
        say(way, round(took[way], 2), "s each")
    except Exception as e:  # one model that fails must not cost the others
        say(way, "FAILED", repr(e)[:600])
    run = None
    torch.cuda.empty_cache()
    json.dump(took, open("/kaggle/working/seconds.json", "w"))
subprocess.run("cd /kaggle/working && tar cf masks.tar */*.png && rm -rf $(ls -d */ | grep -v code)", shell=True)
say("done")
