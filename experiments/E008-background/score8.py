"""Reproduce E007 controls and integrate each new method over the same subsets."""

import csv
import json
from pathlib import Path
from statistics import mean

from encode8 import MODEL_SHA, masks_hash
from PIL import Image
from study import OUT, RESULTS, panel, variants


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    from compare import evaluate
    from panel6 import background, write

    records, images, features = panel()
    payload = json.loads((OUT / "vectors.json").read_text())
    if (
        payload["model"] != MODEL_SHA
        or payload["masks"] != masks_hash(images)
        or set(payload["data"]) != set(images)
    ):
        raise ValueError("Cache mismatch")
    audit = []
    for key, im in images.items():
        features[key].update(payload["data"][key])
        with Image.open(OUT / "masks" / (key + ".png")) as alpha:
            binary = variants(im, alpha)["silhouette"]
            corners = background(binary)
            audit.append(
                dict(
                    group=key,
                    foreground=round(
                        binary.convert("L").histogram()[255] / (im.width * im.height), 5
                    ),
                    corner_retained=round(
                        corners.convert("L").histogram()[255]
                        / (corners.width * corners.height),
                        5,
                    ),
                )
            )
    summary, confusion, individuals = evaluate(
        records,
        features,
        methods=("crop", "background", "majority", "segmented", "silhouette", "grey"),
    )
    previous = read(Path("results/E007/summary.csv"))
    baseline = [
        {k: str(v) for k, v in r.items()}
        for r in summary
        if r["method"] in ("crop", "background", "majority")
    ]
    if baseline != previous:
        raise ValueError("E007 replication failed")
    write(RESULTS / "masks.csv", audit)
    write(RESULTS / "summary.csv", [r for r in summary if r["panel"] in ("ten", "eight")])
    write(
        RESULTS / "confusion.csv",
        [
            r
            for r in confusion
            if r["panel"] == "ten"
            and r["depth"] in (2, "all")
            and r["method"] in ("segmented", "silhouette", "grey")
        ],
    )
    paired = {}
    for r in individuals:
        if r["panel"] != "ten" or r["method"] in ("background", "majority"):
            continue
        entry = paired.setdefault(
            (r["depth"], r["group"]), {k: r[k] for k in ("depth", "target", "group", "truth")}
        )
        entry[r["method"]] = r["expected_hit"]
        entry[r["method"] + "_mode"] = r["modal_prediction"]
    write(RESULTS / "paired.csv", list(paired.values()))
    for r in summary:
        if r["target"] == "RMNH" and r["panel"] in ("ten", "eight"):
            print(
                r["panel"],
                r["depth"],
                r["method"],
                round(
                    100
                    * mean(
                        x["macro"]
                        for x in summary
                        if all(x[k] == r[k] for k in ("panel", "depth", "method"))
                    ),
                    2,
                ),
            )


if __name__ == "__main__":
    main()
