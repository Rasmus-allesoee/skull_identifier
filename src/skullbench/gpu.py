"""Encoders and photographs on a machine with graphics cards or an Apple chip. Needs torch and open_clip.

Crops pass the same steps as in skullid. The whole crop and its two close-ups are letterboxed on black, so
vectors made here match those of the shipped ONNX file.
"""

import io
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from skullbench.photos import read
from skullid.crop import closeups
from skullid.encoders import CLIP, IMAGENET
from skullid.looks import Look, levelled

NAMES = {
    "bioclip2": "hf-hub:imageomics/bioclip-2",
    "bioclip25": "hf-hub:imageomics/bioclip-2.5-vith14",
}
# Untrained encoders of the timm library, described by the first token and the mean of the picture side by side.
PLAIN = {
    "dinov3-small": "vit_small_patch16_dinov3.lvd1689m",  # for rehearsals
    "dinov2-large": "vit_large_patch14_reg4_dinov2.lvd142m",
    "dinov3-large": "vit_large_patch16_dinov3.lvd1689m",
    "dinov3-huge": "vit_huge_plus_patch16_dinov3.lvd1689m",
}


def visual(name, size=224):
    """The image half of an encoder in full precision, with positions stretched to the size."""
    if name == "toy":
        return toy()
    if name in PLAIN:
        return plain(PLAIN[name], size)
    if name.startswith("dinov2"):
        import timm

        letter = dict(s="small", b="base", l="large")[name[-1]]
        return timm.create_model(
            f"vit_{letter}_patch14_dinov2.lvd142m",
            pretrained=True,
            img_size=size,
            num_classes=0,
        )
    import open_clip

    model = open_clip.create_model(NAMES[name], force_image_size=size)
    return model.visual.float()


def plain(name, size, pretrained=True):
    """A timm encoder that gives its first token and the mean over the picture, each at length one."""
    import timm
    import torch

    class Both(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.inner = timm.create_model(
                name, pretrained=pretrained, img_size=size, num_classes=0
            )
            self.output_dim = 2 * self.inner.num_features

        def forward(self, x):
            tokens = self.inner.forward_features(x).float()
            parts = tokens[:, 0], tokens[:, self.inner.num_prefix_tokens :].mean(1)
            return torch.cat([torch.nn.functional.normalize(v, dim=-1) for v in parts], 1)

    return Both()


def stats(name):
    return IMAGENET if name.startswith("dino") else CLIP


def square(im, size):
    pad = ImageOps.pad(im, (size, size), method=Image.Resampling.BICUBIC, color="black")
    return np.asarray(pad, np.uint8)


def whole(im):
    return [im]


def three(im):
    return [im, *closeups(im)]


def grey(im):
    return [levelled(im)]


class Pictures:
    """One stack of images per photograph, as bytes. make lists the images to cut from it.

    A place is where a photograph lies, or a pair of that and its outline.
    """

    def __init__(self, places, size=224, make=whole):
        self.places, self.size, self.make = places, size, make

    def __len__(self):
        return len(self.places)

    def __getitem__(self, i):
        place, more = self.places[i], ()
        try:
            if len(place) == 2:
                place, mask = place
                if mask:
                    more = (Image.open(io.BytesIO(read(mask))).convert("L"),)
            with Image.open(io.BytesIO(read(place))) as im:
                found = [square(x, self.size) for x in self.make(im.convert("RGB"), *more)]
        except OSError:  # a broken file becomes black and is told apart by its flat vector
            found = [np.zeros((self.size, self.size, 3), np.uint8) for _ in self.make(blank())]
        return np.stack(found)


def blank():
    return Image.new("RGB", (32, 32))


def scaled(x, name, device):
    """Bytes in the last axis order of PIL to what the encoder expects."""
    import torch

    mean, deviation = (torch.tensor(v, device=device).view(1, 3, 1, 1) for v in stats(name))
    x = x.to(device, non_blocking=True).permute(0, 3, 1, 2).float() / 255
    return (x - mean) / deviation


def stacks(pictures, batch, workers, kind):
    """Batches of pictures, opened ahead. A Mac starts every worker process with the whole script again, so there threads do it."""
    import torch
    from torch.utils.data import DataLoader

    if kind == "mps":
        return threaded(pictures, batch, torch.from_numpy)
    return DataLoader(pictures, batch, num_workers=workers, pin_memory=True)


def threaded(pictures, batch, made=np.asarray, threads=8):
    """The same batches in the same order from threads, never more than four batches ahead."""
    from collections import deque
    from concurrent.futures import ThreadPoolExecutor

    starts = range(0, len(pictures), batch)
    with ThreadPoolExecutor(threads) as pool:
        open_now = lambda a: [  # noqa: E731
            pool.submit(pictures.__getitem__, i)
            for i in range(a, min(a + batch, len(pictures)))
        ]
        ahead = deque(open_now(a) for a in starts[:4])
        for n in range(len(starts)):
            some = ahead.popleft()
            if n + 4 < len(starts):
                ahead.append(open_now(starts[n + 4]))
            yield made(np.stack([f.result() for f in some]))


def embed(name, model, places, size=224, make=whole, batch=64, workers=4, say=20):
    """Vectors of shape photographs x images x features on every card there is, on an Apple chip, or on the processor.

    Each card keeps its own copy and gets its own part of every batch. torch's DataParallel copies the model
    again for each batch, which made two cards slower than one.
    """
    import copy
    from concurrent.futures import ThreadPoolExecutor

    import torch

    cards = [torch.device("cuda", i) for i in range(torch.cuda.device_count())]
    if not cards and torch.backends.mps.is_available():
        cards = [torch.device("mps")]
    # Processors are slow in half precision. DINOv3 carries a number of 156,000 from block to block, so its weights and that sum
    # stay whole and only what happens inside a block is done in half.
    half = bool(cards) and name.startswith("dinov3")
    kind = torch.float16 if cards and not half else torch.float32
    cards = cards or [torch.device("cpu")]
    model = model.to(kind).eval()
    copies = [copy.deepcopy(model).to(c) for c in cards]
    data = stacks(Pictures(places, size, make), batch * len(cards), workers, cards[0].type)

    def run(i, x):
        with torch.inference_mode(), torch.autocast(cards[i].type, torch.float16, half):
            return copies[i](scaled(x, name, cards[i]).to(kind)).float().cpu().numpy()

    out, start = [], time.time()
    with ThreadPoolExecutor(len(cards)) as pool:
        for n, x in enumerate(data):
            b, v = x.shape[:2]
            found = list(pool.map(run, range(len(cards)), x.flatten(0, 1).chunk(len(cards))))
            out.append(np.concatenate(found).reshape(b, v, -1).astype(np.float16))
            if n % say == 0:
                done = sum(map(len, out))
                speed = round(done * v / (time.time() - start))
                print(done, "of", len(places), speed, "images/s", flush=True)
    copies.clear()
    torch.cuda.empty_cache()
    return np.concatenate(out)


def describe(work):
    """Vectors of every look at every photograph, one file for each list of places. The same job as chips.describe."""
    from skullbench.tune import tuned

    model = tuned(visual(work["encoder"], work["size"]), work["tuned"], 1.0)
    for w in work["lists"]:
        places = [(tuple(p), m and tuple(m)) for p, m in w["places"]]
        look = Look(w["alone"], work.get("grey", False))
        np.save(
            w["file"],
            embed(work["encoder"], model, places, work["size"], look, work["batch"], say=200),
        )


def toy(width=32, blocks=3):
    """A tiny encoder with the parts of a real one, to rehearse the training code without a card."""
    import torch

    class Toy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.conv1 = torch.nn.Conv2d(3, width, 56, 56)
            layers = [
                torch.nn.TransformerEncoderLayer(width, 2, 64, 0.0, batch_first=True)
                for _ in range(blocks)
            ]
            self.transformer = torch.nn.Module()
            self.transformer.resblocks = torch.nn.ModuleList(layers)
            self.ln_post = torch.nn.LayerNorm(width)
            self.proj = torch.nn.Parameter(torch.randn(width, 16) * width**-0.5)
            self.output_dim = 16

        def forward(self, x):
            x = self.conv1(x).flatten(2).transpose(1, 2)
            for b in self.transformer.resblocks:
                x = b(x)
            return self.ln_post(x).mean(1) @ self.proj

    return Toy()


if __name__ == "__main__":
    describe(json.loads(Path(sys.argv[1]).read_text()))
