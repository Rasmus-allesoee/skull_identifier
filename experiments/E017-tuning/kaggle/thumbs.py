"""Small versions of every listed photograph, on a processor machine."""

import csv
import glob
import json
import os
import time

from skullbench.photos import Shards, fetch

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
listed = glob.glob("/kaggle/input/**/photos.csv", recursive=True)[0]
rows = list(csv.DictReader(open(listed)))
rows = rows[SETTINGS["part"] :: SETTINGS["parts"]][: SETTINGS["most"]]
print(len(rows), "photographs listed", flush=True)
out, missing, size = Shards("/kaggle/working/thumbs"), [], 0
for n, (r, data) in enumerate(fetch(rows, "small"), 1):
    if data is None:
        missing.append(r["id"])
    else:
        size += len(data)
        out.add(f"thumbs/{r['id']}.jpg", data)
    if n % 20000 == 0:
        print(n, round(size / 1e9, 2), "GB", len(missing), "missing", round(time.time() - start), "s", flush=True)
out.close()
open("/kaggle/working/missing.txt", "w").write("\n".join(missing))
print("done", len(rows) - len(missing), "kept", len(missing), "missing", round(time.time() - start), "s")
