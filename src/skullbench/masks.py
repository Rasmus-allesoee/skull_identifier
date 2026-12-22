"""E008 silhouette challenger. U²-NetP on two CPU threads, no mask repair."""

from pathlib import Path

from PIL import Image

from skullbench.common import digest

U2NETP = Path("runs/E008/u2netp.onnx")
U2NETP_SHA = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"


class Masker:
    def __init__(self, path=U2NETP):
        import onnxruntime as ort

        if digest(path.read_bytes()) != U2NETP_SHA:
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


def binary(alpha):
    return alpha.convert("L").point(lambda x: 255 if x >= 128 else 0)


def silhouette(alpha):
    return binary(alpha).convert("RGB")


def on_black(im, mask):
    """Keep the photographed skull and replace everything outside its mask."""
    return Image.composite(im, Image.new("RGB", im.size), binary(mask))
