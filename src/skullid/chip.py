"""An encoder on a graphics chip, several times faster than the same one on a processor.

The weights lie in two safetensors files in half precision. The trunk holds the first blocks, which no training has touched, and serves every encoder.
The top holds the blocks that learned skulls. Needs torch, which the outline of the skull needs too.
"""

import hashlib
import math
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


def turns(rows, columns, apart, device):
    """Sine and cosine that tell DINOv3 where every patch lies. Centres run from -1 to 1 along each side, whatever the size of the picture."""
    import torch

    periods = 100.0 ** (4 * torch.arange(apart // 4, device=device).float() / apart)
    y, x = ((torch.arange(n, device=device) + 0.5) / n * 2 - 1 for n in (rows, columns))
    at = torch.stack(torch.meshgrid(y, x, indexing="ij"), -1).reshape(-1, 2, 1)
    angle = (2 * math.pi * at / periods).flatten(1).repeat(1, 2)
    return angle.sin(), angle.cos()


def gaze(w, x, apart=64):
    """What DINOv3 makes of a stack of pictures, its first token and the mean over the picture, each at length one.

    From block to block it carries a number of 156,000, more than half precision holds. So that sum stays whole, and only
    what happens inside a block is counted in the precision of the weights.
    """
    import torch
    from torch.nn import functional as F

    def norm(x, k):
        weight, bias = (w[f"{k}.{part}"].float() for part in ("weight", "bias"))
        return F.layer_norm(x, x.shape[-1:], weight, bias, 1e-5)

    line = lambda x, k: F.linear(x, w[k + ".weight"], w.get(k + ".bias"))  # noqa: E731
    first = w["patch_embed.proj.weight"]
    kind = first.dtype
    x = F.conv2d(x.to(kind), first, w["patch_embed.proj.bias"], stride=first.shape[-1])
    sine, cosine = (t.to(kind) for t in turns(*x.shape[2:], apart, x.device))
    x = x.flatten(2).transpose(1, 2).float()
    n, _, width = x.shape
    own = torch.cat([w["cls_token"], w["reg_token"]], 1).float()
    x, extra = torch.cat([own.expand(n, -1, -1), x], 1), own.shape[1]

    def turned(z):
        a, b = z[:, :, extra:].chunk(2, -1)
        there = z[:, :, extra:] * cosine + torch.cat([-b, a], -1) * sine
        return torch.cat([z[:, :, :extra], there], 2)

    for i in range(1 + max(int(k.split(".")[1]) for k in w if k.startswith("blocks."))):
        at = f"blocks.{i}."
        z = line(norm(x, at + "norm1").to(kind), at + "attn.qkv").chunk(3, -1)
        q, k, v = (a.reshape(n, -1, width // apart, apart).transpose(1, 2) for a in z)
        z = F.scaled_dot_product_attention(turned(q), turned(k), v)
        z = line(z.transpose(1, 2).reshape(n, -1, width), at + "attn.proj")
        x = x + z.float() * w[at + "gamma_1"].float()
        z = norm(x, at + "norm2").to(kind)
        if (
            at + "mlp.fc1_g.weight" in w
        ):  # the larger ones let one half open and close the other
            z = F.silu(line(z, at + "mlp.fc1_g")) * line(z, at + "mlp.fc1_x")
        else:
            z = F.gelu(line(z, at + "mlp.fc1"))
        x = x + line(z, at + "mlp.fc2").float() * w[at + "gamma_2"].float()
    x = norm(x, "norm")
    return torch.cat([F.normalize(z, dim=-1) for z in (x[:, 0], x[:, extra:].mean(1))], 1)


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

        x = torch.from_numpy(tensor(im, self.spec.stats, self.spec.pixels))
        see = gaze if "cls_token" in self.weights else sight
        with torch.inference_mode():
            out = see(self.weights, x.to(self.device, torch.float16)).float().cpu().numpy()
        return checked(out, self.spec)
