"""Does another way of seeing help the pair? Untuned DINOv3 and four close windows along the skull, from what kaggle/eyes.py stored.

Each is tried in two places, inside the grey half, whose naming step then learns from both descriptions together, and as a third voice beside the pair. How much it counts is chosen
on the first half of the finders, by the surprise at the right name, and scored on the second. Writes results/E019/eyes.csv.
Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/eyes.py
"""

import csv
from pathlib import Path

import numpy as np
from mistakes import SHARP, Bench
from place import HOME, OUT
from thin import Arm

from skullid.species import SPECIES

SEEN, FEW = Path("runs/E019/eyes"), 20


def stored(name, rows):
    with np.load(SEEN / f"said-{name}.npz") as z:
        return [str(k) for k in z["names"]], z["scores"][rows]


def main():
    b = Bench()
    with np.load(HOME / "seen-every.npz") as z:
        seen = {k: z[k] for k in z}
    rows, who = seen["rows"], seen["who"]
    truth, finds = b.truth[rows], b.finds[rows]
    people = np.unique(who)
    first = np.isin(
        who, np.random.default_rng(19).choice(people, len(people) // 2, replace=False)
    )
    old = np.isin(truth, list(SPECIES))
    base = Arm("runs/E019/thin", f"old@{FEW}", seen, rows)
    names = np.array(base.names)
    depth = np.array([base.finds.get(k, 0) for k in names])
    short = np.isin(names, list(SPECIES))
    middle = short | (depth >= np.sort(depth)[-101])
    lists = dict(northern=short, about_100=middle, world=np.ones(len(names), bool))
    place = {k: base.place(m) for k, m in lists.items()}
    out = []

    def told(label, grey=None, third=None):
        """Right answers on every list for one arrangement. third holds scores and their weight."""
        row = dict(arrangement=label)
        for title, keep in lists.items():
            arm = base
            if grey is not None:
                arm = object.__new__(Arm)
                arm.__dict__ = base.__dict__ | dict(grey=grey)
            k, s = arm.pair(keep)
            if third is not None:
                extra, weight = third
                extra = extra[:, keep] * SHARP
                s = s + weight * (extra - extra.max(1, keepdims=True))
            s = s + (place[title] if title != "northern" else 0)
            known = finds & np.isin(truth, k)
            p = s - s.max(1, keepdims=True)
            p = p - np.log(np.exp(p).sum(1, keepdims=True))
            at = {n: i for i, n in enumerate(k)}
            mine = p[np.arange(len(p)), [at.get(t, 0) for t in truth]]
            hit = k[s.argmax(1)] == truth
            for half, some in (("first", first), ("second", ~first)):
                m = known & some & (old if title == "northern" else True)
                row[f"{title}_{half}"] = round(100 * float(hit[m].mean()), 2)
                row[f"{title}_{half}_surprise"] = round(float(-mine[m].clip(-12).mean()), 4)
        out.append(row)
        print(
            *(f"{a}={v}" for a, v in row.items() if "surprise" not in a),
            "| surprise",
            row["northern_first_surprise"],
            row["about_100_first_surprise"],
            row["world_first_surprise"],
            flush=True,
        )

    told("pair")
    for tag in ("teeth-colour", "teeth-grey", "dinov3-large"):
        for share in (0.5, 1.0):
            if (SEEN / f"said-grey+{share}x{tag}.npz").exists():
                k, s = stored(f"grey+{share}x{tag}", rows)
                if k != base.names:
                    raise ValueError("Other names")
                told(f"grey half with {share} x {tag}", grey=s)
    for tag in ("teeth-colour-0.6", "teeth-grey-0.6", "dinov3-large-0.3", "dinov3-large-0.6"):
        k, s = stored(tag, rows)
        for weight in (0.15, 0.3, 0.5, 0.75, 1.0):
            told(f"pair and {weight} x {tag}", third=(s, weight))
    k, s = stored("grey+1.0xdinov3-large", rows)
    for tag in ("teeth-colour-0.6", "dinov3-large-0.3"):
        for weight in (0.15, 0.3, 0.5):
            told(
                f"grey half with 1.0 x dinov3-large, and {weight} x {tag}",
                grey=s,
                third=(stored(tag, rows)[1], weight),
            )
    with open(OUT / "eyes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
