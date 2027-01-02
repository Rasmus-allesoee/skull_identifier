"""Teach the naming step the finds that E017 and E018 left out. The encoders stay as they are, so a processor is enough.

For the development pair every arm is scored at home from what is stored here, one score per name for each development find. For the pair that is shipped only the chosen arm is
learned, and its layer is kept. Nobody from the locked test teaches, with any photograph.
An arm may name which kinds of a job teach, such as {"kinds": {"blair-see": ["photos"]}}, as which world they count, and how much each job is trusted.
An arm may also hide species, "finds" or "all" of their photographs, so that only the pictures in SETTINGS["scans"] can teach them. "only" says which names those teach, and
"few" keeps them to names with fewer finds than that, and "kinds" says whether they show 3D scans, museum skulls off their ground (types) or both. Pictures of scans come without a side. All pictures of a skull vote on which way is up.
A run of learn.py is named with its look, such as learn-scans:grey. It brings all its teachers along, so such an arm only says which kinds stay away ("without": ["scans"]) and which
world a kind counts as ("as": {"scans": "museums"}). The finds of AnimalClue are scored beside the development finds and teach nothing.
"everyone" lets the finds that measured progress teach too, for the layer that is shipped.
"least" keeps only names with so many finds in the layer. The others can be added from a second layer, see Joined in thin.py.
"""

import csv
import glob
import json
import os
import subprocess
import time
from collections import Counter

subprocess.run("pip install -q scipy 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402

from skullbench import scan, wide  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
of_run = lambda name, run: next(p for p in find(name) if f"/skull-{run}/" in p)  # noqa: E731
about = {
    r["name"]: r for p in SETTINGS["rows"] for f in find(p) for r in csv.DictReader(open(f))
}
away = json.load(
    open(find("away.json")[0])
)  # finders of the locked test, and those whose finds measure progress


def both(folder, stem=""):
    return unit(
        sum(np.load(f"{folder}/{stem}{w}.npy").astype(np.float32) for w in ("photo", "alone"))
    )


def held(run):
    """Rows and vectors of a finished run, without its pasted pictures. In the shipped run the checked finds teach too."""
    job, _, look = run.partition(":")
    path = of_run("names.json", job)
    if look:
        rows = json.load(open(path))["rows"]
        if SETTINGS.get("everyone"):  # the layer that is shipped, where nothing is left to measure with
            rows = [dict(r, role="teach", reviewed="1") if r["role"] == "check" else r for r in rows]
        return rows, both(os.path.dirname(path), f"{look}-")
    rows, x = json.load(open(path))["rows"], both(os.path.dirname(path), "tuned-")
    keep = [i for i, r in enumerate(rows) if r["role"] in ("teach", "check")]
    rows = [
        dict(rows[i], reviewed="1", role="teach" if run.endswith("-final") else rows[i]["role"])
        for i in keep
    ]
    return rows, x[keep]


def sided(run, rows, x):
    """The side that every picture of a scan shows. A plain fit on the teachers looks at each, and then all pictures of a skull vote."""
    known, y = held(run)
    keep = [i for i, r in enumerate(known) if r["role"] == "teach" and r["view"] in scan.SIDES]
    side = np.array([scan.SIDES.index(known[i]["view"]) for i in keep])
    a = np.c_[y[keep], np.ones(len(keep))]
    much = (len(side) / 3 / np.bincount(side))[side][:, None]
    fit = np.linalg.solve(
        (a * much).T @ a + 3 * np.eye(a.shape[1]), (a * much).T @ np.eye(3)[side]
    )
    chance = np.exp(6 * np.c_[x, np.ones(len(x))] @ fit)
    chance /= chance.sum(1, keepdims=True)
    skulls, out, sure = {}, [None] * len(rows), []
    for i, r in enumerate(rows):
        skulls.setdefault(r["uid"], []).append(i)
    for some in skulls.values():
        towards = [[float(v) for v in rows[i]["towards"].split()] for i in some]
        _, sides, won = scan.upright(towards, chance[some])
        sure.append(won)
        for i, s in zip(some, sides, strict=True):
            out[i] = s
    say(
        len(skulls),
        "skulls turned upright, alone right about",
        round(
            float(
                np.mean(
                    [scan.SIDES[k] == s for k, s in zip(chance.argmax(1), out, strict=True)]
                )
            ),
            3,
        ),
        "sure",
        np.quantile(sure, (0.05, 0.5)).round(2),
    )
    return out


sides_of = {}  # the sides of the scans for every encoder, found once
KINDS = ("scans", "types")


def scanned(run, arm, finds):
    """The pictures of 3D scans and of museum skulls, of the kinds and names that the arm allows."""
    job = SETTINGS["scans"]
    folder = os.path.dirname(next(p for p in find("names.json") if f"/skull-{job}/all/" in p))
    names = json.load(open(f"{folder}/names.json"))
    keep = [i for i, n in enumerate(names) if about.get(n, {}).get("kind") in KINDS]
    rows, x = [about[names[i]] for i in keep], both(folder, f"{run}-")[keep]
    twins = SETTINGS.get("twins", {})  # names that the scans write otherwise than the tool
    rows = [dict(r, label=twins.get(r["label"], r["label"])) for r in rows]
    if run not in sides_of:
        sides_of[run] = [r["view"] for r in rows]
        turned = [i for i, r in enumerate(rows) if r["kind"] == "scans"]
        for i, side in zip(turned, sided(run, [rows[i] for i in turned], x[turned]), strict=True):
            sides_of[run][i] = side
    only, kinds = arm["scans"].get("only"), arm["scans"].get("kinds", KINDS)
    few = arm["scans"].get("few", float("inf"))
    some = [i for i, r in enumerate(rows) if (only is None or r["label"] in only) and r["kind"] in kinds and finds[r["label"]] < few]
    trust = arm["scans"].get("trust", 1.0)
    return [
        dict(rows[i], view=sides_of[run][i], role="teach", reviewed="0", world=arm["scans"].get("world", "museums"),
             trust=float(rows[i]["trust"]) * trust)
        for i in some
    ], x[some]  # fmt: skip


def more(run, arm):
    """The new finds as the same encoder saw them. While progress is measured, nobody who measures it may teach, since many of these are further pictures of the same skull."""
    not_these = set(away["locked"]) | (set() if run.endswith("-final") else set(away["check"]))
    rows, x = [], []
    for job in SETTINGS["more"]:
        kinds = arm.get("kinds", {}).get(job)
        if kinds == []:
            continue
        folder = os.path.dirname(
            next(p for p in find("names.json") if f"/skull-{job}/all/" in p)
        )
        names = json.load(open(f"{folder}/names.json"))
        some, y = [about[n] for n in names], both(folder, f"{run}-")
        keep = [
            i
            for i, r in enumerate(some)
            if r["who"] not in not_these and (kinds is None or r["kind"] in kinds)
        ]
        world, trust = arm.get("world", {}).get(job), arm.get("trust", 1.0)
        trust = trust.get(job, 1.0) if isinstance(trust, dict) else trust
        rows += [
            dict(some[i], role="teach", reviewed="0", world=world or some[i]["world"],
                 trust=float(some[i]["trust"]) * trust)
            for i in keep
        ]  # fmt: skip
        x.append(y[keep])
    return rows, np.concatenate(x)


def brought(run, arm):
    """What a run of learn.py stored, with a side for every picture of a scan."""
    rows, x = held(run)
    if run not in sides_of:
        sides_of[run] = [r["view"] for r in rows]
        turned = [i for i, v in enumerate(sides_of[run]) if not v]
        if turned:
            some = [dict(rows[i], towards=about[rows[i]["name"]]["towards"]) for i in turned]
            for i, side in zip(turned, sided(run, some, x[turned]), strict=True):
                sides_of[run][i] = side
    keep = [i for i, r in enumerate(rows) if r["role"] != "teach" or r["kind"] not in arm.get("without", [])]
    world = arm.get("as", {})
    return [dict(rows[i], view=sides_of[run][i], world=world.get(rows[i]["world"], rows[i]["world"])) for i in keep], x[keep]


def learned(run, arm):
    rows, x = brought(run, arm) if ":" in run else held(run)
    if ":" not in run and arm.get("more", 1):
        new, y = more(run, arm)
        known = Counter(r["label"] for r in rows if r["role"] == "teach") + Counter(
            r["label"] for r in new
        )
        keep = [i for i, r in enumerate(new) if known[r["label"]] >= 2]
        rows, x = (
            rows + [new[i] for i in keep],
            np.concatenate([x, y[keep]]),
        )
    hide, what = set(arm.get("hide", [])), arm.get("what", "all")
    keep = [
        i
        for i, r in enumerate(rows)
        if r["role"] != "teach"
        or r["label"] not in hide
        or (what == "finds" and r["world"] != "finds")
    ]
    rows, x = [rows[i] for i in keep], x[keep]
    if arm.get("least"):
        n = Counter(r["label"] for r in rows if r["role"] == "teach" and r["world"] == "finds")
        keep = [i for i, r in enumerate(rows) if r["role"] != "teach" or n[r["label"]] >= arm["least"]]
        rows, x = [rows[i] for i in keep], x[keep]
    if "scans" in arm:
        new, y = scanned(run, arm, Counter(r["label"] for r in rows if r["role"] == "teach" and r["world"] == "finds"))
        missing = set(arm["scans"].get("only") or []) - {r["label"] for r in new}
        say(len(new), "pictures of", Counter(r["kind"] for r in new), "teach, without any:", sorted(missing))
        rows, x = rows + new, np.concatenate([x, y])
    some = wide.share(rows, arm.get("most", 200))
    rows, x = [r for r, k in zip(rows, some, strict=True) if k], x[some]
    label, view, world, role = (
        np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role")
    )
    trust, teach = np.array([float(r["trust"] or 0) for r in rows]), role == "teach"
    fitted = wide.fit(
        x[teach],
        label[teach],
        view[teach],
        world[teach],
        trust[teach],
        prior=1.0,
        **arm.get("fit", {}),
    )
    finds = Counter(label[teach & (world == "finds")])
    return rows, x, fitted, finds


for name, arm in SETTINGS["arms"].items():
    for run in SETTINGS["runs"]:
        rows, x, fitted, finds = learned(run, arm)
        teach = sum(r["role"] == "teach" for r in rows)
        say(name, run, teach, "teachers,", len(fitted["keys"]), "classes")
        stem = f"/kaggle/working/{name}-{run.replace(':', '.')}"
        json.dump(dict(finds), open(f"{stem}-finds.json", "w"))
        species, sides = zip(*fitted["keys"], strict=True)
        arrays = dict(
            centre=fitted["style"][0],
            matrix=fitted["style"][1],
            directions=fitted["directions"],
            offsets=fitted["offsets"],
        )
        final = run.endswith("-final") or not any(r["role"] == "check" for r in rows)
        np.savez(
            f"{stem}.npz" if final else f"{stem}-layer.npz",
            names=np.array(species),
            sides=np.array(sides),
            blend=16.0,
            **{k: v.cpu().numpy() for k, v in arrays.items()},
        )
        if final:
            continue
        check = np.array([r["role"] in ("check", "clue") for r in rows])
        s, keys = wide.scores(fitted, x[check]), np.array([k for k, _ in fitted["keys"]])
        listed = np.unique(keys)
        out = np.stack([wide.worlds.added(s[:, keys == k], 16.0) for k in listed], 1)
        truth = np.array([r["label"] for r in rows])[check]
        role = np.array([r["role"] for r in rows])[check]
        finds_of = np.array([r["world"] == "finds" for r in rows])[check] & np.isin(
            truth, listed
        ) & (role == "check")  # fmt: skip
        say(
            "SAID",
            name,
            run,
            int((listed[out.argmax(1)] == truth)[finds_of].sum()),
            "of",
            int(finds_of.sum()),
            "among",
            len(listed),
            "names",
        )
        files = np.array([r.get("name", "") for r in rows])[check]
        np.savez_compressed(f"{stem}.npz", names=listed, scores=out.astype(np.float32), files=files, role=role, truth=truth)
say("done")
