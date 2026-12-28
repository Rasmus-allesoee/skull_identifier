"""Find the skull in a photograph, and look closer at both ends of it.

U²-NetP marks what stands out and the crop follows it. The encoder sees 224 pixels, so a
close-up of each end brings back teeth and sutures that the whole skull loses.

That small model may take an eye socket, a hand or a ruler for the skull. The model that cuts skulls out makes such mistakes
less often and other ones, so where the two disagree both places are looked at.
"""

import hashlib
from pathlib import Path

from PIL import Image

U2NETP = Path("runs/E008/u2netp.onnx")
U2NETP_SHA = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"
MARGIN = 0.06
FEWEST = 50  # mask pixels below which the whole photograph is kept
CLOSE = 0.6  # share of the long side in one close-up, so the two overlap
LARGEST = 1000  # pixels kept before cutting the close-ups


class Masker:
    """Soft mask of the most salient object. Two CPU threads, no repair."""

    def __init__(self, path=U2NETP):
        import onnxruntime as ort

        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != U2NETP_SHA:
            raise ValueError("Weight mismatch")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )

    def __call__(self, im):
        """Soft mask at input size. An empty response stays empty."""
        import numpy as np

        a = np.asarray(im.resize((320, 320), Image.Resampling.LANCZOS), dtype=np.float32)
        a /= max(float(a.max()), 1)
        a -= [0.485, 0.456, 0.406]
        a /= [0.229, 0.224, 0.225]
        name = self.model.get_inputs()[0].name
        z = self.model.run(None, {name: np.ascontiguousarray(a.transpose(2, 0, 1)[None])})[0]
        z = z[0, 0]
        if not np.isfinite(z).all() or np.ptp(z) == 0:
            return Image.new("L", im.size)
        z = (z - z.min()) / np.ptp(z)
        return Image.fromarray((z * 255).round().astype("uint8")).resize(
            im.size, Image.Resampling.BILINEAR
        )


def propose(im, masker):
    """Box around the marked object with a small margin, in pixels of the photograph."""
    import numpy as np

    small = im.copy()
    small.thumbnail((1200, 1200))
    ys, xs = np.nonzero(np.asarray(masker(small)) >= 128)
    if len(xs) < FEWEST:
        return [0, 0, *im.size]
    scale = im.width / small.width
    x0, x1 = np.percentile(xs, [0.5, 99.5]) * scale
    y0, y1 = np.percentile(ys, [0.5, 99.5]) * scale
    pad = MARGIN * max(x1 - x0, y1 - y0)
    box = (
        max(x0 - pad, 0),
        max(y0 - pad, 0),
        min(x1 + pad, im.width),
        min(y1 + pad, im.height),
    )
    return [int(v) for v in box]


def around(alpha, size):
    """Box around the biggest thing in an outline of the whole photograph, with the same margin. None when there is nothing."""
    import numpy as np

    from skullid.looks import largest

    solid = np.asarray(alpha) > 128
    if solid.sum() < FEWEST:
        return None
    ys, xs = np.nonzero(largest(solid))
    across, down = size[0] / alpha.width, size[1] / alpha.height
    x0, x1 = xs.min() * across, (xs.max() + 1) * across
    y0, y1 = ys.min() * down, (ys.max() + 1) * down
    pad = MARGIN * max(x1 - x0, y1 - y0)
    box = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, size[0]), min(y1 + pad, size[1])
    return [int(v) for v in box]


def overlap(a, b):
    """Shared area of two boxes over the area they cover together."""
    wide = max(min(a[2], b[2]) - max(a[0], b[0]), 0)
    high = max(min(a[3], b[3]) - max(a[1], b[1]), 0)
    area = lambda v: (v[2] - v[0]) * (v[3] - v[1])  # noqa: E731
    return wide * high / max(area(a) + area(b) - wide * high, 1)


def closeups(im):
    """The two ends of a crop along its long side."""
    small = im.copy()
    small.thumbnail((LARGEST, LARGEST))
    w, h = small.size
    side = max(min(w, h), int(CLOSE * max(w, h)))
    if w >= h:
        return small.crop((0, 0, side, h)), small.crop((w - side, 0, w, h))
    return small.crop((0, 0, w, side)), small.crop((0, h - side, w, h))
