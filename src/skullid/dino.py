"""DINOv2-S/14 ONNX features from RGB crops. No automatic weight downloads."""

import hashlib

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

MODEL_SHA = "f22797eabf810a75e41de68d378541ebea372122b25c4ce3ef25ff618250c20a"


def tensor(im):
    square = ImageOps.pad(
        im.convert("RGB"), (224, 224), method=Image.Resampling.BICUBIC, color="black"
    )
    pixels = np.array(square, dtype=np.float32) / 255
    pixels -= np.array([0.485, 0.456, 0.406], dtype=np.float32)
    pixels /= np.array([0.229, 0.224, 0.225], dtype=np.float32)
    return np.ascontiguousarray(pixels.transpose(2, 0, 1)[None])


class Encoder:
    def __init__(self, path):
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != MODEL_SHA:
                raise ValueError("Unexpected ONNX model")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )

    def __call__(self, im):
        (tokens,) = self.session.run(["last_hidden_state"], {"pixel_values": tensor(im)})
        if tokens.shape != (1, 257, 384) or not np.isfinite(tokens).all():
            raise ValueError("Invalid image features")
        return tokens[0, 0].tolist()
