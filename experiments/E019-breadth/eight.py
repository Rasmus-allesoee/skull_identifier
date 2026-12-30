"""Does the pair name skulls as well when its encoders count with eight bits?

Reads the finds that kaggle/light.py described and names them with the layers learned from full vectors, once from the full and once from the light ones.
eight.py FOLDER [FOLDER]   the fetched outputs of light-grey and light-free-a. With one of them the other eye stays full
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from mistakes import Bench
from place import HOME, OUT
from thin import Arm

from skullid.species import SPECIES
from skullid.worlds import added

FULL = {"grey": Path("runs/E018/grey/grey"), "free-a": Path("runs/E018/free-a")}
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731


def named(eye, x, listed):
    """The scores of a layer of refit.py, one column for each name, from photographs and skulls alone."""
    with np.load(f"runs/E019/layer-{eye}/half-{eye}-layer.npz") as z:
        layer = {k: z[k] for k in z}
    x = unit(unit(x[:, 0].astype(np.float32)) + unit(x[:, 1].astype(np.float32)))
    s = unit((x - layer["centre"]) @ layer["matrix"]) @ layer["directions"].T + layer["offsets"]
    return np.stack([added(s[:, layer["names"] == k], float(layer["blend"])) for k in listed], 1).astype(np.float32)


def eye_of(eye, light):
    """Stored, full and light scores of every described find, and how alike the vectors are."""
    names = json.loads((FULL[eye] / "names.json").read_text())
    at = {n: i for i, n in enumerate(names["names"])}
    check = {names["names"][i]: j for j, i in enumerate(i for i, r in enumerate(names["rows"]) if r["role"] == "check")}
    files = [str(n) for n in light["names"]]
    i = np.array([at[n] for n in files])
    full = np.stack([np.load(FULL[eye] / f"tuned-{way}.npy", mmap_mode="r")[i] for way in ("photo", "alone")], 1)
    with np.load(f"runs/E019/layer-{eye}/half-{eye}.npz") as z:
        listed, stored = z["names"], z["scores"][[check[n] for n in files]]
    near = (unit(full.astype(np.float32)) * unit(light["vectors"].astype(np.float32))).sum(2)
    return files, listed, dict(stored=stored, full=named(eye, full, listed), light=named(eye, light["vectors"], listed)), near


class Finds:
    """Names described development finds with the pair, in the four ways that the rules ask about."""

    def __init__(self, files, listed):
        b = Bench()
        with np.load(HOME / "seen-every.npz") as z:
            seen = {k: z[k] for k in z}
        truth_of = dict(zip(b.files, b.truth, strict=True))
        row_of = {b.files[r]: j for j, r in enumerate(seen["rows"])}
        self.placed = np.array([n in row_of for n in files])
        self.truth = np.array([truth_of[n] for n in files])
        self.old = np.isin(self.truth, list(SPECIES))
        self.arm = arm = object.__new__(Arm)
        arm.names, arm.few = [str(k) for k in listed], 20
        arm.finds = json.loads(Path("runs/E019/layer-grey/half-grey-finds.json").read_text())
        where = {str(k): i for i, k in enumerate(seen["names"])}
        arm.at = np.array([where.get(k, -1) for k in arm.names])
        here = [row_of[n] for n in files if n in row_of]
        arm.seen = {k: v[here] if k.startswith(("bent", "bones")) else v for k, v in seen.items()}

    def right(self, some):
        """Which finds get their right name, from the scores of both eyes."""
        arm, truth, old, placed = self.arm, self.truth, self.old, self.placed
        short, every = np.isin(arm.names, list(SPECIES)), np.ones(len(arm.names), bool)
        arm.eyes = [some["free-a"], some["grey"]]
        k, s = arm.pair(short)
        north = (k[s.argmax(1)] == truth)[old]
        k, s = arm.pair(every)
        place = k[(s[placed] + arm.place(every)).argmax(1)] == truth[placed]
        alone = {eye: (np.array(arm.names)[short][x[:, short].argmax(1)] == truth)[old] for eye, x in some.items()}
        return dict(
            northern_33=north,
            northern_place=place[old[placed]],
            others_place=place[~old[placed]],
            all_place=place,
            **{f"{eye}_alone_33": v for eye, v in alone.items()},
        )


def beside(what, a, c, one="full", other="light"):
    """Two ways to name the same finds, a before and c after."""
    won, lost = int((c & ~a).sum()), int((a & ~c).sum())
    # The change of a share when each find is drawn again, since both ways see the same finds.
    error = 100 * np.sqrt(max(won + lost - (won - lost) ** 2 / len(a), 0)) / len(a)
    return {
        "what": what,
        "finds": len(a),
        one: int(a.sum()),
        other: int(c.sum()),
        "points": round(float(100 * (c.mean() - a.mean())), 2),
        "error": round(float(error), 2),
        f"only_{other}": won,
        f"only_{one}": lost,
    }


def main(*folders):
    eyes = {}
    for folder in folders:
        eye = "free-a" if "free-a" in folder else "grey"
        with np.load(Path(folder) / "light.npz") as z:
            files, listed, scores, near = eye_of(eye, {k: z[k] for k in z})
        eyes[eye] = dict(zip(files, range(len(files)), strict=True)), scores
        print(
            eye,
            len(files),
            "finds, alike",
            near.mean(0).round(4),
            "lowest",
            near.min(0).round(3),
            "stored against recomputed",
            np.abs(scores["stored"] - scores["full"]).max(),
        )
    files = sorted(set.intersection(*(set(at) for at, _ in eyes.values())))
    finds, rest = Finds(files, listed), {}
    for eye in FULL:
        if eye not in eyes:
            names = json.loads((FULL[eye] / "names.json").read_text())
            check = {names["names"][i]: j for j, i in enumerate(i for i, r in enumerate(names["rows"]) if r["role"] == "check")}
            with np.load(f"runs/E019/layer-{eye}/half-{eye}.npz") as z:
                rest[eye] = z["scores"][[check[n] for n in files]]
    hits = {way: finds.right({eye: scores[way][[at[n] for n in files]] for eye, (at, scores) in eyes.items()} | rest) for way in ("full", "light")}
    out = [beside(what, hits["full"][what], hits["light"][what]) for what in hits["full"]]
    print(*out, sep="\n")
    with open(OUT / "eight.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
