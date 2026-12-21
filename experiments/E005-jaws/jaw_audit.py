"""Reproduce E005 from local crops, source cache and recorded visual judgments."""

import csv
import json
import sys
from pathlib import Path

from panel import HERE, OUT, locked, rows
from PIL import Image
from symmetry import screen, symmetry

sys.path.insert(0, str(HERE.parent / "E003-triage"))
from gate import accept, features, flags  # noqa: E402


def evaluate(panel, key, status, im, view="p"):
    values = features(im)
    score = symmetry(im)
    baseline = accept(view, values)
    pixel = not flags(values)
    return dict(
        panel=panel,
        id=key,
        specimen=key[:2],
        status=status,
        overlap=score,
        pixel=int(pixel),
        pixel_plus=int(screen(pixel, score)),
        e003=int(baseline),
        e005=int(screen(baseline, score)),
    )


def cases():
    for r in rows(Path("results/E003/views.csv")):
        k = r["id"]
        with Image.open(f"runs/E003/{k}.png") as im:
            yield evaluate(
                "development", k, "clean" if int(r["safe"]) else r["hazards"], im, k[-1]
            )
    for r in rows(Path("results/E004/gate.csv")):
        k = r["id"]
        if r["kind"] == "clean":
            continue
        with Image.open(f"runs/E004/jaw-{k}.png") as im:
            yield evaluate(
                "dev_jaw" if r["kind"] == "jaw" else "followup_lat",
                k,
                "single" if "-" in k or k.endswith("l") else "joined",
                im,
                k[2],
            )
    boxes = json.loads((HERE / "boxes.json").read_text())
    panel = locked()
    if len(set(c for c, _, _ in panel)) != len(panel):
        raise ValueError("Duplicate catalogue")
    for i, (r, (_, path, _)) in enumerate(
        zip(rows(HERE / "reference.csv"), panel, strict=True), 1
    ):
        k = r["id"]
        if k != f"{i:02}":
            raise ValueError("Reference order changed")
        with Image.open(OUT / f"{k}.png") as im:
            yield evaluate("fresh", k, r["status"], im)
        with Image.open(path) as source:
            group = boxes.get(k, [])
            for j, box in enumerate(group):
                native = tuple(
                    round(b * d / n)
                    for b, d, n in zip(box, source.size * 2, (480, 360) * 2, strict=True)
                )
                jaw = source.crop(native)
                jaw.save(OUT / f"jaw-{k}-{j}.png")
                yield evaluate(
                    "fresh_jaw", f"{k}-{j}", "single" if len(group) == 2 else "joined", jaw
                )


def summary(items, method):
    good = [r for r in items if r["status"] == "clean"]
    bad = [r for r in items if r["status"] != "clean"]

    def ids(group):
        return {r["specimen"] for r in group}

    errors = [r for r in bad if r[method]]
    lost = [r for r in good if not r[method]]
    return dict(
        method=method,
        unsafe=len(bad),
        passed_unsafe=len(errors),
        unsafe_specimens=len(ids(bad)),
        passed_unsafe_specimens=len(ids(errors)),
        useful=len(good),
        lost=len(lost),
        useful_specimens=len(ids(good)),
        lost_specimens=len(ids(good) - ids([r for r in good if r[method]])),
    )


def save(name, items):
    path = Path("results/E005")
    path.mkdir(exist_ok=True, parents=True)
    with (path / name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=items[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)


if __name__ == "__main__":
    data = list(cases())
    save("views.csv", data)
    groups = {
        p: [r for r in data if r["panel"] == p] for p in sorted({r["panel"] for r in data})
    }
    groups["controls"] = [
        r for r in groups["development"] if r["id"] in "07p 12p 13p 14p 15p 20p".split()
    ]
    groups["fresh_single"] = [r for r in groups["fresh_jaw"] if r["status"] == "single"]
    save(
        "summary.csv",
        [
            dict(panel=p, **summary(items, m))
            for p, items in groups.items()
            for m in ("e003", "e005", "pixel", "pixel_plus")
        ],
    )
