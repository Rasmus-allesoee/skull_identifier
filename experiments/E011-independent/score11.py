"""Score locked independent skulls against the frozen Naturalis bank."""

import json
import math
from pathlib import Path
from statistics import mean

from freeze11 import HERE, OUT, check_independent, reviewed, scored

from skullbench import bank
from skullbench.common import lock, write
from skullbench.evaluate import compare_groups
from skullbench.masks import U2NETP_SHA
from skullid.dino import MODEL_SHA
from skullid.prototypes import unit

RESULTS = Path("results/E011")
FAMILY = {
    "Callosciurus notatus": "Sciuridae",
    "Martes foina": "Mustelidae",
    "Martes martes": "Mustelidae",
    "Mustela nivalis": "Mustelidae",
    "Myotis mystacinus": "Vespertilionidae",
    "Pipistrellus pipistrellus": "Vespertilionidae",
    "Plecotus auritus": "Vespertilionidae",
    "Sciurus vulgaris": "Sciuridae",
    "Sundasciurus tenuis": "Sciuridae",
    "Vulpes vulpes": "Canidae",
}
ARMS = ("rgb", "fusion")
DEPTHS = (1, 2, 8, None)


def wilson(hits, n, z=1.96):
    """95% interval for a proportion of independent specimens."""
    p = hits / n
    mid = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)


def load():
    reference, features = bank.load()
    features = {k: dict(rgb=v["crop"], fusion=v["fusion"]) for k, v in features.items()}
    _, keep, _ = reviewed()
    check_independent(keep, reference)
    cache = json.loads((OUT / "vectors.json").read_text())
    if (
        lock(keep) != (HERE / "groups.sha256").read_text().strip()
        or cache["panel"] != lock(keep)
        or (cache["model"], cache["mask"]) != (MODEL_SHA, U2NETP_SHA)
        or set(cache["data"]) != {r["key"] for r in keep}
    ):
        raise ValueError("Stale features")
    keep = scored(keep)
    poses = {}
    for pose, suffix in (("photographed", ""), ("left", "_left")):
        poses[pose] = {}
        for k in (r["key"] for r in keep):
            v = cache["data"][k]
            rgb, shape = (v.get(m + suffix, v[m]) for m in ("rgb", "shape"))
            poses[pose][k] = dict(rgb=rgb, fusion=unit(rgb) + unit(shape))
    return reference, features, keep, poses


def predict(reference, features, keep, poses):
    labels = sorted(FAMILY)
    for depth in DEPTHS:
        for pose, vectors in poses.items():
            if depth and pose == "left":
                continue
            everything = features | vectors
            for arm, r, dist in compare_groups(
                reference, keep, everything, depth, ARMS, candidates=labels
            ):
                yield dict(
                    depth=depth or "all",
                    pose=pose,
                    arm=arm,
                    key=r["key"],
                    kind=r["kind"],
                    source=r["source"],
                    quality=r["quality"],
                    truth=r["label"],
                    hit=dist[r["label"]],
                    family=sum(p for k, p in dist.items() if FAMILY[k] == FAMILY[r["label"]]),
                    mode=min(dist, key=lambda k: (-dist[k], k)),
                )


def within(reference, features):
    """Leave one bank specimen out, all others as references."""
    for r in reference:
        rest = [x for x in reference if x["key"] != r["key"]]
        for arm, _, dist in compare_groups(
            rest, [r], features, None, ARMS, candidates=sorted(FAMILY)
        ):
            yield dict(arm=arm, truth=r["label"], hit=dist[r["label"]])


def table(rows, reference_rows):
    out = []
    for depth, pose in sorted({(r["depth"], r["pose"]) for r in rows}, key=str):
        for kind in ("collection", "field"):
            chosen = [
                r for r in rows if (r["depth"], r["pose"], r["kind"]) == (depth, pose, kind)
            ]
            for label in sorted({r["truth"] for r in chosen}):
                cell = dict(depth=depth, pose=pose, kind=kind, truth=label)
                for arm in ARMS:
                    group = [r for r in chosen if (r["truth"], r["arm"]) == (label, arm)]
                    cell["n"] = len(group)
                    cell[arm] = mean(r["hit"] for r in group)
                    cell[arm + "_family"] = mean(r["family"] for r in group)
                for arm in ARMS:
                    same = [
                        r["hit"]
                        for r in reference_rows
                        if (r["truth"], r["arm"]) == (label, arm)
                    ]
                    cell["naturalis_" + arm] = mean(same)
                out.append(cell)
    return out


def panels(rows):
    """Primary panels and their quality strata at every depth and pose."""
    out = []
    for depth, pose in sorted({(r["depth"], r["pose"]) for r in rows}, key=str):
        for panel, kind, quality in (
            ("collections", "collection", None),
            ("field fox", "field", None),
            ("field fox clear", "field", "clear"),
            ("field fox hard", "field", "hard"),
        ):
            row = dict(depth=depth, pose=pose, panel=panel)
            for arm in ARMS:
                group = [
                    r
                    for r in rows
                    if (r["depth"], r["pose"], r["arm"], r["kind"]) == (depth, pose, arm, kind)
                    and quality in (None, r["quality"])
                    and (kind == "collection" or r["truth"] == "Vulpes vulpes")
                ]
                cells = {}
                for r in group:
                    cells.setdefault(r["truth"], []).append(r["hit"])
                cells = {k: v for k, v in cells.items() if len(v) >= 2}
                row["n"] = sum(map(len, cells.values()))
                row["species"] = len(cells)
                row[arm] = mean(map(mean, cells.values()))
            out.append(row)
    return out


if __name__ == "__main__":
    reference, features, keep, poses = load()
    rows = list(predict(reference, features, keep, poses))
    loo = list(within(reference, features))
    RESULTS.mkdir(parents=True, exist_ok=True)
    write(RESULTS / "predictions.csv", rows)
    write(RESULTS / "species.csv", table(rows, loo))
    write(RESULTS / "panels.csv", panels(rows))
    for r in panels(rows):
        print(r)
    for r in table(rows, loo):
        if (r["depth"], r["pose"]) == ("all", "photographed") and r["n"] >= 5:
            for arm in ARMS:
                low, high = wilson(r[arm] * r["n"], r["n"])
                print(r["kind"], r["truth"], arm, f"{r[arm]:.2f} [{low:.2f}, {high:.2f}]")
