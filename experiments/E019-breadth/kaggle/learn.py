"""The training of January. One encoder learns from finds, museum skulls and pictures of 3D scans of every species, and then describes what the naming step needs.

january.csv holds the photographs, laid.csv of any job those that lie on a new ground with a known outline. SETTINGS["kinds"] says which of these teach, as which world, and how much all
pictures of one skull count together. Nothing is named here. refit.py does that on a processor, so the graphics cards only train and describe. all/names.json lists the photographs,
and all/LOOK-WAY.npy their vectors, for the looks colour and grey and the ways photo and alone. With everyone, those whose finds measure progress teach too.
With a toy encoder and no graphics card it is a rehearsal.
"""

import csv
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch

subprocess.run(f"pip install -q {'-U timm ' * ('dinov3' in os.environ['JOB'])}open_clip_torch 2>&1 | tail -1", shell=True)
from skullbench import ground, wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402
from skullbench.tune import averaged, tuned  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
images, folder = str(nearby("/kaggle/input", "/tmp/photos")), work / "all"
where = index(images)
folder.mkdir()
FIELDS = ["name", "label", "genus", "family", "view", "world", "who", "trust", "role", "reviewed", "record", "kind", "uid"]


def table(path, rows, fields=None):
    with open(path, "w") as f:
        out = csv.DictWriter(f, fields or list(rows[0]), lineterminator="\n", extrasaction="ignore", restval="")
        out.writeheader()
        out.writerows(rows)


photos = [r | dict(kind="photo") for r in csv.DictReader(open(find("january.csv")[0])) if r["name"] in where]
for r in photos:
    if r["role"] in ("spare", "clue") and SETTINGS.get("everyone"):
        r["role"] = "teach"
    if r["role"] == "plenty" and SETTINGS.get("enough"):  # further finds of names that have hundreds, drawn no more often for it
        r["role"] = "teach"
photos = [r for r in photos if r["role"] not in ("spare", "plenty")]
family = {r["label"]: r["family"] for p in find("families.csv") for r in csv.DictReader(open(p))}
twins = {r["name"]: r["label"] for p in find("twins.csv") for r in csv.DictReader(open(p))}
laid, unknown = [], Counter()
for r in (r for p in find("laid.csv") for r in csv.DictReader(open(p))):
    about = SETTINGS["kinds"].get(r["kind"])
    if about and r["name"] in where:
        label = twins.get(r["label"], r["label"])
        if not label:  # a fossil, or a name that no database knows
            continue
        if label not in family:
            unknown[label] += 1
            continue
        laid.append(
            r
            | dict(
                label=label, genus=label.split()[0], family=family[label], world=about["world"], role="teach", reviewed="0", most=about.get("most", 10**9), total=about.get("total")
            )
        )
if unknown:
    sys.exit(f"No family for {unknown}")
# So many pictures of a skull may teach, and together they count as much as total photographs
order, count, some = np.random.default_rng(5).permutation(len(laid)), Counter(), []
for i in order:
    r = laid[i]
    skull = r["kind"], r.get("uid") or r["name"]
    count[skull] += 1
    if count[skull] <= r["most"]:
        some.append(r)
count = Counter((r["kind"], r.get("uid") or r["name"]) for r in some)
for r in some:
    if r["total"]:
        r["trust"] = round(min(1, r["total"] / count[r["kind"], r.get("uid") or r["name"]]), 4)
rows = photos + some
if SETTINGS.get("everyone"):
    rows += [r | dict(role="teach") for r in photos if r["role"] == "check"]
say(len(where), "files,", len(rows), "rows", Counter((r["role"], r["kind"], r["world"]) for r in rows))
if SETTINGS.get("rows_most"):  # a rehearsal
    count, few = Counter(), []
    for i in np.random.default_rng(0).permutation(len(rows)):
        r = rows[i]
        count[r["kind"], r["world"], r["role"]] += 1
        few += [r] * (count[r["kind"], r["world"], r["role"]] <= SETTINGS["rows_most"])
    rows = few
if not all(any(r["kind"] == k for r in rows) for k in SETTINGS["kinds"]):
    sys.exit("A kind of picture is missing")
# Outlines of crops come from their own jobs, those of laid pictures lie beside them
outlines = [r for n in ("outline-[0-9]*.csv", f"cut-{SETTINGS['cut']}.csv") for p in find(n) for r in csv.DictReader(open(p)) if r["file"] in where]
outlines += [r | dict(file=r["name"].replace(".jpg", ".png")) for r in some]
teach = {r["name"] for r in rows if r["role"] == "teach"} - {r["name"] for r in rows if r["role"] == "check"}
grounds = [r for p in find("ground-[0-9]*.csv") for r in csv.DictReader(open(p)) if r["file"] in where and (r["name"] in teach or SETTINGS.get("rows_most"))]
FOUND = ["name", "file", "area", "unsure", "biggest", "agree"]
table(work / "teach.csv", rows, FIELDS)
table(work / "outlines.csv", [r | dict(agree=r.get("agree") or 1) for r in outlines], FOUND)
table(work / "grounds.csv", grounds)
masks = {r["name"]: where[r["file"]] for r in outlines if ground.usable(r)}
say(len(outlines), "outlines,", len(grounds), "empty grounds,", len({r["label"] for r in rows}), "names,", sum(r["name"] in masks for r in rows), "rows with an outline")


def trained(name, **other):
    """Train in a folder of its own and give back the last check."""
    out = work / name
    out.mkdir(exist_ok=True)
    settings = SETTINGS | dict(table=str(work / "teach.csv"), images=images, outlines=str(work), out=str(out), batch=SETTINGS["batch"] // max(cards, 1)) | other
    (out / "settings.json").write_text(json.dumps(settings))
    command = [*(["torchrun", f"--nproc_per_node={cards}"] if cards else [sys.executable]), "-m", "skullbench.tune", str(out / "settings.json")]
    here = os.environ | dict(PYTHONPATH=str(work / "code"), OMP_NUM_THREADS="1")
    if not cards:  # torchrun waits for ever for its own name on a Mac
        here |= dict(LOCAL_RANK="0", RANK="0", WORLD_SIZE="1", MASTER_ADDR="127.0.0.1", MASTER_PORT="29511", GLOO_SOCKET_IFNAME="lo0" if sys.platform == "darwin" else "lo")
    with subprocess.Popen(command, env=here, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as run:
        for line in run.stdout:
            print(line[:600], end="", flush=True)
    if run.returncode:
        sys.exit("The training failed")
    last = json.loads((out / "history.json").read_text())["history"][-1]
    if (out / "guesses.json").exists() and out != work:
        shutil.copy(out / "guesses.json", work / f"guesses-{name}.json")
    if out != work:
        shutil.rmtree(out)
    return last


cards = len(subprocess.run("nvidia-smi -L", shell=True, capture_output=True, text=True).stdout.splitlines())
if SETTINGS.get("trials"):  # short trainings that each change something, and nothing more. One that does not fit into memory does not stop the rest
    found = {}
    for name, other in SETTINGS["trials"].items():
        try:
            found[name] = trained(name, **(dict(steps=SETTINGS["trial"], check=SETTINGS["trial"], broad=True) | other))
        except SystemExit as error:
            found[name] = dict(failed=str(error))
        (work / "trials.json").write_text(json.dumps(found, indent=1))
        say("SAID", name, {k: found[name].get(k) for k in ("right", "every", "mean", "failed")})
    shutil.rmtree(work / "code")
    sys.exit()
if SETTINGS.get("tuned"):  # only described, by the mean of the weights if several runs are named
    tuned_at = work / "tuned.pt"
    torch.save({k: v.half() for k, v in averaged([next(p for p in find("tuned.pt") if f"/skull-{run}/" in p) for run in SETTINGS["tuned"]]).items()}, tuned_at)
else:
    if SETTINGS.get("rates"):  # a new kind of encoder first shows in short trainings how fast it should learn
        found = {rate: trained(f"rate-{rate}", rate=rate, steps=SETTINGS["rates_steps"], check=SETTINGS["rates_steps"])["right"] for rate in SETTINGS["rates"]}
        SETTINGS["rate"] = max(found, key=found.get)
        say("SAID rates", found, "the best is", SETTINGS["rate"])
    trained(".")
    tuned_at = work / "tuned.pt"

from skullbench import gpu  # noqa: E402
from skullid.looks import Look  # noqa: E402

once = {}
for r in rows:  # a find that both measures and teaches is described once
    once.setdefault(r["name"], r)
rows = list(once.values())
# Pictures of scans have no side yet, so they are counted by name alone
rows = [r for r, k in zip(rows, wide.share(rows, SETTINGS["most"]), strict=True) if k]
before, known = {}, set()
if SETTINGS.get("known"):  # a run that the same encoder described in part. Only the rest is looked at, and everything is stored together
    at = os.path.dirname(next(p for p in find("names.json") if f"/skull-{SETTINGS['known']}/all/" in p))
    old = json.load(open(f"{at}/names.json"))
    before, known = {p.stem: np.load(p) for p in Path(at).glob("*.npy")}, set(old["names"])
    rows = [r for r in rows if r["name"] not in known]
about = (old["rows"] if known else []) + [{k: r.get(k, "") for k in FIELDS} for r in rows]
json.dump(dict(names=[r["name"] for r in about], rows=about), open(folder / "names.json", "w"))
say(len(rows), "photographs to describe")
visual = tuned(gpu.visual(SETTINGS["encoder"], SETTINGS["size"]), tuned_at, 1.0)
for look in SETTINGS["looks"]:
    for way in ("photo", "alone"):
        places = [(where[r["name"]], masks.get(r["name"]) if way == "alone" or look == "grey" else None) for r in rows]
        x = unit(gpu.embed(SETTINGS["encoder"], visual, places, SETTINGS["size"], Look(way == "alone", look == "grey"), 48, say=100).astype(np.float32))
        x = unit(x[:, 0] + 0.5 * x[:, 1:].sum(1))
        if not np.isfinite(x).all():
            sys.exit("Broken numbers")
        x = x.astype(np.float16)
        np.save(folder / f"{look}-{way}.npy", np.concatenate([before[f"{look}-{way}"], x]) if known else x)
        say("described", look, way)
shutil.rmtree(work / "code")
say("done")
