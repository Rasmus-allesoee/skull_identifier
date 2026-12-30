"""Describe skulls with a tuned encoder whose weights have eight bits, as the identifier runs it on a processor. For tests on Kaggle, where each job writes the encoder itself."""

import os
import shutil

import numpy as np


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)


def session(weights, to, name="bioclip25"):
    """The encoder with the tuned blocks in weights, one scale for each column of a matrix. Needs open_clip, onnx and about 12 GB for a few minutes."""
    import onnxruntime as ort
    import torch
    from onnxruntime.quantization import QuantType, quantize_dynamic

    from skullbench import gpu
    from skullbench.tune import tuned

    visual, wide = tuned(gpu.visual(name, 224), weights, 1.0).eval(), f"{to}-wide"
    os.makedirs(wide, exist_ok=True)
    with torch.inference_mode():
        torch.onnx.export(
            visual, torch.zeros(1, 3, 224, 224), f"{wide}/model.onnx", input_names=["pixels"], output_names=["vector"],
            dynamic_axes=dict(pixels={0: "n"}, vector={0: "n"}), opset_version=17, dynamo=False,
        )  # fmt: skip
    quantize_dynamic(
        f"{wide}/model.onnx", to, weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul", "Gemm"], per_channel=True
    )  # fmt: skip
    shutil.rmtree(wide)
    return ort.InferenceSession(str(to), providers=["CPUExecutionProvider"])


def seen(encoder, pictures, name="bioclip25"):
    """One vector from the whole skull and both its ends, as in skullid.worlds.blend."""
    import torch

    from skullbench import gpu

    x = torch.from_numpy(np.stack([gpu.square(p, 224) for p in pictures]))
    x = gpu.scaled(x, name, "cpu").numpy()
    x = unit(encoder.run(None, {"pixels": x})[0].astype(np.float32))
    return unit(x[0] + 0.5 * x[1:].sum(0))
