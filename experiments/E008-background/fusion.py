"""Exploratory equal-weight feature concatenation, without refitting the encoder."""

import json

from encode8 import MODEL_SHA, masks_hash
from study import OUT, RESULTS, panel

from skullid.prototypes import unit


def main():
    from compare import evaluate
    from panel6 import write

    records, images, features = panel()
    payload = json.loads((OUT / "vectors.json").read_text())
    if payload["model"] != MODEL_SHA or payload["masks"] != masks_hash(images):
        raise ValueError("Cache mismatch")
    for key, row in features.items():
        row["fusion"] = unit(row["crop"]) + unit(payload["data"][key]["silhouette"])
    summary, _, individuals = evaluate(records, features, methods=("fusion",))
    write(RESULTS / "fusion_pairs.csv", [r for r in individuals if r["panel"] == "ten"])
    write(RESULTS / "fusion.csv", [r for r in summary if r["panel"] in ("ten", "eight")])


if __name__ == "__main__":
    main()
