"""Fit the naming recipe on the vectors of earlier runs, away from the owner's Mac. No graphics card is needed.

For every run it writes two models as skullid.identify stores them. held never saw the development finders and is for setting the confidence,
full learned from everybody except the locked test.
"""

import csv
import glob
import json
import os
import time

import numpy as np

from skullbench import wide

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
known = {r["name"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/teach.csv", recursive=True)[0]))}
for job, stem in SETTINGS["runs"]:
    here = lambda name: [p for p in glob.glob(f"/kaggle/input/**/{name}", recursive=True) if f"/skull-{job}/" in p][0]  # noqa: B023, E731
    names, x = json.load(open(here("names.json"))), np.load(here(f"{stem}.npy")).astype(np.float32)
    there = [i for i, n in enumerate(names) if n in known]
    rows, x = [known[names[i]] for i in there], x[there]
    column = lambda k: np.array([r[k] for r in rows])  # noqa: B023, E731
    label, view, world, trust = column("label"), column("view"), column("world"), column("trust").astype(float)
    keep = wide.share(rows, SETTINGS["most"], SETTINGS.get("without", []))
    for which, use in (("held", keep & (column("role") == "teach")), ("full", keep)):
        made = wide.fit(x[use], label[use], view[use], world[use], trust[use], sharp=SETTINGS["sharp"])
        arrays = dict(centre=made["style"][0], matrix=made["style"][1], directions=made["directions"], offsets=made["offsets"])
        arrays = {k: v.cpu().numpy() for k, v in arrays.items()}
        species, sides = zip(*made["keys"], strict=True)
        np.savez(f"/kaggle/working/{job}-{stem}-{which}.npz", names=np.array(species), sides=np.array(sides), blend=SETTINGS["sharp"], **arrays)
        print(job, stem, which, int(use.sum()), "photographs", len(species), "classes", round(time.time() - start), "s", flush=True)
