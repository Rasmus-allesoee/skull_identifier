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


def shape(size, square):
    """The size a model sees. Dynamic keeps the shape of the picture in steps of 32 pixels."""
    if square:
        return LONG, LONG
    return tuple(max(round(v * LONG / max(size) / 32), 1) * 32 for v in size)


class Outliner:
    """Soft outline of the main object, as a grey picture of the size of the photograph."""

    def __init__(self, name="BiRefNet_dynamic", device="cpu"):
        import torch
        from transformers import AutoModelForImageSegmentation

        self.device, self.square = torch.device(device), name != "BiRefNet_dynamic"
        self.kind = torch.float16 if self.device.type == "cuda" else torch.float32
        model = AutoModelForImageSegmentation.from_pretrained(
            f"ZhengPeng7/{name}", revision=VERSIONS[name], trust_remote_code=True
        )
        self.model = model.to(self.device, self.kind).eval()

    def __call__(self, im):
        import numpy as np
        import torch

        size = shape(im.size, self.square)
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
