"""Collapse the E006-E011 crops and masks into two locked image sets. Run once."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / d) for d in ("E011-independent", "E009-replication")]
sys.path += [str(HERE.parent / d) for d in ("E008-background", "E007-depth")]
from freeze9 import prepare  # noqa: E402
from freeze11 import reviewed, scored  # noqa: E402
from shortcut import masks  # noqa: E402

from skullbench import bank, sets  # noqa: E402
from skullbench.common import digest  # noqa: E402

if __name__ == "__main__":
    reference, _ = bank.load()
    _, old, _, _, new, _ = prepare()
    crops = {r["key"]: (old | new)[r["key"]].convert("RGB") for r in reference}
    if any(digest(crops[r["key"]].tobytes()) != r["pixels"] for r in reference):
        raise ValueError("Crop differs from the locked bank")
    print(sets.save("naturalis-palatal-images-v1", reference, crops, {k: masks(k) for k in crops}))
    _, keep, images = reviewed()
    keep = [dict(r, collection=r["source"]) for r in scored(keep)]
    images = {r["key"]: images[r["key"]] for r in keep}
    print(sets.save("independent-palatal-v1", keep, images, {k: masks(k) for k in images}))
