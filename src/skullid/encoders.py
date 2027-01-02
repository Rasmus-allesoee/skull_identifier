"""Image encoders exported to ONNX. No automatic weight downloads.

Every encoder gets the whole crop, letterboxed on black to 224 px, so teeth and
rostrum are never cut off. Only the channel statistics and output token differ.
NumPy and ONNX Runtime load on first use, so pins stay readable without them.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

IMAGENET = ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))
CLIP = ((0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711))


@dataclass(frozen=True)
class Spec:
    sha: str
    size: int
    stats: tuple
    tokens: bool  # True when the model returns all tokens and the first is the summary
    light: bool = False  # weights of eight bits, which many processors count with in hardware
    chip: tuple = ()  # (file, sha) of the same encoder for a graphics chip, see chip.py
    pixels: int = 224  # length of the sides of the square that it looks at


TRUNK = "bioclip25-trunk", "e37b993afc020676ad626b6ea9621c75a21ded72cb40b681db3b981e293ae1bf"
COLOUR = (
    TRUNK,
    (
        "bioclip25-colour-top",
        "9853215dd66924e84079676ef01e07bd468e9170e65bbd718e160790c14f199b",
    ),
)
GREY = (
    TRUNK,
    ("bioclip25-grey-top", "ef98db36ad27a81d98b53343b70fe80c4dfc19bf29057e76fe947aac8266f300"),
)

SPECS = {
    "dinov2-s": Spec(
        "f22797eabf810a75e41de68d378541ebea372122b25c4ce3ef25ff618250c20a", 384, IMAGENET, True
    ),
    "dinov2-b": Spec(
        "320d1012a6fc65b101fc85ca30ee7a47b2e4f6a2e8bd78fb9d7036def0e30cb0", 768, IMAGENET, True
    ),
    "dinov2-l": Spec(
        "305351060a1939d944e2dbe97dd64e4937ce5a220dce254e4cd74c7e4777d6ac", 1024, IMAGENET, True
    ),
    "bioclip2": Spec(
        "b64acb14f867d54770a9adbbaa763c0fc7499d627768f08225d645f5a3c596c1", 768, CLIP, False
    ),
    # BioCLIP 2.5 Huge with its last 12 blocks trained on skulls in E017.
    "bioclip25-skulls": Spec(
        "f84c10d3aed1c98f68a428ca9a391400195b7b4745e8204250382451c16c3143", 1024, CLIP, False
    ),
    # The two that answer together since E018. Both learned to look past the ground, the second without colour.
    "bioclip25-colour": Spec(
        "2f6c09d61a263e2430e5c00f75a1ecabf4321df4b789a6725a13c20414df4f56",
        1024,
        CLIP,
        False,
        chip=COLOUR,
    ),
    "bioclip25-grey": Spec(
        "596243c934ab9c74335a3c334d67ead7fd596e0dbd885ec79099e7d009324ac6",
        1024,
        CLIP,
        False,
        chip=GREY,
    ),
    # The same two with weights of eight bits, one scale for each column. As right in E019 and several times faster.
    "bioclip25-colour-light": Spec(
        "ebbe1e9c1108c4da8d8e2f031ac656d8f6b260acacd88b608ad915e72832063a",
        1024,
        CLIP,
        False,
        True,
        COLOUR,
    ),
    "bioclip25-grey-light": Spec(
        "e5d84680a9ee18b7fd80fc7c13f378b4d23b085b28be6567b5d3295a2d740606",
        1024,
        CLIP,
        False,
        True,
        GREY,
    ),
}


def tensor(im, stats=IMAGENET, pixels=224):
    import numpy as np

    square = ImageOps.pad(
        im.convert("RGB"), (pixels, pixels), method=Image.Resampling.BICUBIC, color="black"
    )
    pixels = np.array(square, dtype=np.float32) / 255
    pixels -= np.array(stats[0], dtype=np.float32)
    pixels /= np.array(stats[1], dtype=np.float32)
    return np.ascontiguousarray(pixels.transpose(2, 0, 1)[None])


def checked(out, spec):
    """The one vector that says what the picture shows, as a list."""
    import numpy as np

    shape = (1, 257, spec.size) if spec.tokens else (1, spec.size)
    if out.shape != shape or not np.isfinite(out).all():
        raise ValueError("Invalid image features")
    return (out[0, 0] if spec.tokens else out[0]).tolist()


class Encoder:
    """One image in, one feature list out. Refuses weights that differ from the pin.

    lean keeps the weights in half precision as they lie in the file and widens them layer by layer. That takes 1.4 GB
    instead of 4.1 for the largest encoder, gives the same numbers and costs about a second per image.
    Encoders with weights of eight bits are small as they are, so they always run at full speed.
    """

    def __init__(self, name, path, threads=2, lean=True):
        import onnxruntime as ort

        self.spec = SPECS[name]
        with Path(path).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != self.spec.sha:
                raise ValueError("Unexpected ONNX model")
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        if lean and not self.spec.light:
            options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
            options.enable_cpu_mem_arena = options.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )
        self.input = self.session.get_inputs()[0].name

    def __call__(self, im):

        return checked(
            self.session.run(None, {self.input: tensor(im, self.spec.stats, self.spec.pixels)})[
                0
            ],
            self.spec,
        )
