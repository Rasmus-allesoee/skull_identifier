"""Cut the skull out of its photograph with one BiRefNet model, so that it can be looked at without its ground.

The weights come from Hugging Face under the MIT licence, 444 MB for dynamic and 178 MB for lite, and stay in its cache. Their code comes with
them, so the version is pinned. Needs torch, transformers, timm, kornia and einops.
"""

from PIL import Image

VERSIONS = {
    "BiRefNet_dynamic": "78e1ef2c1b94a3ac6447fa45b505f79783350e31",
    "BiRefNet_lite": "2ae66b9b0d60c56f52edeb37328a1fa5e425bfcc",
}
LONG = 1024  # pixels on the long side, which is what the models were trained at


def quickest():
    """The graphics chip of an Nvidia card or of an Apple computer, or else the processor."""
    try:
        import torch
    except ImportError:  # models without an outline need no torch
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def shape(size, square, long=LONG):
    """The size a model sees. Dynamic keeps the shape of the picture in steps of 32 pixels."""
    if square:
        return long, long
    return tuple(max(round(v * long / max(size) / 32), 1) * 32 for v in size)


def bent(input, offset, weight, bias=None, stride=1, padding=0, mask=None):
    """What torchvision.ops.deform_conv2d gives, in half the time on a processor, where the original uses a single core.

    Every point of the kernel becomes one picture read at the shifted places, with nothing outside the edges.
    """
    import torch
    from torch.nn import functional as F

    (down, across), (top, left) = (
        (v, v) if isinstance(v, int) else tuple(v) for v in (stride, padding)
    )
    (h, w), (kh, kw), (rows, columns) = input.shape[-2:], weight.shape[-2:], offset.shape[-2:]
    y0 = (torch.arange(rows, device=input.device) * down - top).view(1, rows, 1)
    x0 = (torch.arange(columns, device=input.device) * across - left).view(1, 1, columns)
    out = 0
    for k in range(kh * kw):
        i, j = divmod(k, kw)
        y, x = y0 + i + offset[:, 2 * k], x0 + j + offset[:, 2 * k + 1]
        at = torch.stack((x * 2 / max(w - 1, 1) - 1, y * 2 / max(h - 1, 1) - 1), -1)
        seen = F.grid_sample(input, at, padding_mode="zeros", align_corners=True)
        if mask is not None:
            seen = seen * mask[:, k : k + 1]
        out = out + F.conv2d(seen, weight[:, :, i : i + 1, j : j + 1])
    return out if bias is None else out + bias.view(1, -1, 1, 1)


def lightened(model):
    """The same model with weights of eight bits where it multiplies matrices. Left as it is where torch cannot do that on this processor."""
    import torch

    engine = next(
        (k for k in ("x86", "fbgemm") if k in torch.backends.quantized.supported_engines), None
    )
    if engine is None or not hasattr(torch.ao, "quantization"):
        return model
    torch.backends.quantized.engine = engine
    return torch.ao.quantization.quantize_dynamic(
        model, {torch.nn.Linear}, dtype=torch.qint8, inplace=True
    )


class Outliner:
    """Soft outline of the main object, as a grey picture of the size of the photograph.

    long is the size the model sees. light counts with eight bits on a processor, which overlaps 0.999 with the full outline.
    """

    def __init__(self, name="BiRefNet_dynamic", device="cpu", long=LONG, light=False):
        import sys

        import torch
        from transformers import AutoModelForImageSegmentation

        self.device, self.square = torch.device(device), name != "BiRefNet_dynamic"
        self.kind = torch.float32 if self.device.type == "cpu" else torch.float16
        model = AutoModelForImageSegmentation.from_pretrained(
            f"ZhengPeng7/{name}", revision=VERSIONS[name], trust_remote_code=True
        )
        self.long, self.model = long, model.to(self.device, self.kind).eval()
        if self.device.type == "cpu":
            sys.modules[type(model).__module__].deform_conv2d = bent
            self.model = lightened(self.model) if light else self.model

    def __call__(self, im, long=None):
        import numpy as np
        import torch

        size = shape(im.size, self.square, long or self.long)
        way = Image.Resampling.LANCZOS if max(size) < max(im.size) else Image.Resampling.BICUBIC
        x = np.asarray(im.convert("RGB").resize(size, way), np.float32) / 255
        x = (x - np.float32([0.485, 0.456, 0.406])) / np.float32([0.229, 0.224, 0.225])
        x = torch.from_numpy(x.transpose(2, 0, 1)[None]).to(self.device, self.kind)
        with torch.inference_mode():
            z = self.model(x)[-1].float().sigmoid()
        z = torch.nn.functional.interpolate(
            z, im.size[::-1], mode="bilinear", align_corners=False
        )
        return Image.fromarray((z[0, 0] * 255).round().clip(0, 255).byte().cpu().numpy())
