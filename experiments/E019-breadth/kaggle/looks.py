"""Pack small copies of the crops that a person has to look at. Needs no graphics card."""

import csv
import glob
import io
import json
import os

from PIL import Image

from skullbench.photos import Shards, index, read

SETTINGS = json.loads(os.environ["JOB"])
rows = list(
    csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['rows']}", recursive=True)[0]))
)
where, out, kept = index("/kaggle/input"), Shards("/kaggle/working/looks"), 0
for r in rows:
    if r["look"] == "1" and r["name"] in where:
        im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
        im.thumbnail((SETTINGS.get("long", 420),) * 2)
        held = io.BytesIO()
        im.save(held, "JPEG", quality=88)
        out.add(r["name"], held.getvalue())
        kept += 1
out.close()
print(kept, "of", sum(r["look"] == "1" for r in rows), "packed")
