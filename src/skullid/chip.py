"""An encoder on a graphics chip, several times faster than the same one on a processor.

The weights lie in two safetensors files in half precision. The trunk holds the first blocks, which no training has touched, and serves every encoder.
The top holds the blocks that learned skulls. Needs torch, which the outline of the skull needs too.
"""

import hashlib
from pathlib import Path

from skullid.encoders import SPECS, checked, tensor

HELD = {}  # a trunk on its chip, shared by the encoders that stand on it


def loaded(path, sha, device):
    from safetensors.torch import load_file

    with Path(path).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != sha:
            raise ValueError(f"Unexpected weights in {path}")
    return load_file(path, device=device)


def sight(w, x, heads=16):
    """What the image half of a CLIP makes of a stack of pictures, from its weights by name."""
    import torch
    from torch.nn import functional as F

    norm = lambda x, k: F.layer_norm(x, x.shape[-1:], w[k + ".weight"], w[k + ".bias"])  # noqa: E731
    line = lambda x, k, dot=".": F.linear(x, w[f"{k}{dot}weight"], w[f"{k}{dot}bias"])  # noqa: E731
    patch = w["conv1.weight"].shape[-1]
    x = F.conv2d(x, w["conv1.weight"], stride=patch).flatten(2).transpose(1, 2)
    n, _, width = x.shape
    first = w["class_embedding"].expand(n, 1, width)
    x = norm(torch.cat([first, x], 1) + w["positional_embedding"], "ln_pre")
    blocks = 1 + max(int(k.split(".")[2]) for k in w if k.startswith("transformer."))
    for i in range(blocks):
        at = f"transformer.resblocks.{i}."
        q, k, v = line(norm(x, at + "ln_1"), at + "attn.in_proj", "_").chunk(3, -1)
        q, k, v = (z.reshape(n, -1, heads, width // heads).transpose(1, 2) for z in (q, k, v))
        z = F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(n, -1, width)
        x = x + line(z, at + "attn.out_proj")
        x = x + line(F.gelu(line(norm(x, at + "ln_2"), at + "mlp.c_fc")), at + "mlp.c_proj")
    return norm(x[:, 0], "ln_post") @ w["proj"]


def files(name, folder):
    """The two files of an encoder, or nothing when it has none or they are not on this computer."""
    paths = [Path(folder) / f"{file}.safetensors" for file, _ in SPECS[name].chip]
    return paths if paths and all(p.exists() for p in paths) else None


class ChipEncoder:
    """One image in, one feature list out, like encoders.Encoder."""

    def __init__(self, name, folder, device):
        self.spec, self.device, w = SPECS[name], device, {}
        for path, (_, sha) in zip(files(name, folder), self.spec.chip, strict=True):
            key = sha, device
            if key not in HELD:
                HELD[key] = loaded(path, sha, device)
            w |= HELD[key]
        self.weights = w

    def __call__(self, im):
        import torch

        x = torch.from_numpy(tensor(im, self.spec.stats)).to(self.device, torch.float16)
        with torch.inference_mode():
            out = sight(self.weights, x).float().cpu().numpy()
        return checked(out, self.spec)
