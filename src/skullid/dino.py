"""The DINOv2-S/14 reference encoder. See encoders.py for the shared implementation."""

from skullid import encoders
from skullid.encoders import tensor

__all__ = ["MODEL_SHA", "Encoder", "tensor"]
MODEL_SHA = encoders.SPECS["dinov2-s"].sha


class Encoder(encoders.Encoder):
    def __init__(self, path):
        super().__init__("dinov2-s", path)
