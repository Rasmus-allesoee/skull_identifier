"""Numbered sheets of crops to judge by eye, drawn where the crops are. Small enough to send home."""

import csv
import glob
import io
import json
import math
import os
import time

from PIL import Image, ImageDraw

from skullbench.photos import index, read

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
where = index("/kaggle/input")
rows = list(csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['table']}", recursive=True)[0])))
rows = [r for r in rows if r["name"] in where]
across, down, side = SETTINGS["across"], SETTINGS["down"], SETTINGS["side"]
size, order = across * down, []
for n in range(math.ceil(len(rows) / size)):
    page = Image.new("RGB", (across * side, down * (side + 13)), "white")
    draw = ImageDraw.Draw(page)
    for i, r in enumerate(rows[n * size : (n + 1) * size]):
        x, y = i % across * side, i // across * (side + 13)
        try:
            im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
            im.thumbnail((side - 4, side - 4), Image.Resampling.LANCZOS)
            page.paste(im, (x, y + 13))
        except OSError:
            pass
        draw.text((x + 2, y + 1), f"{i + 1} {r['words'][: side // 6 - 3]}", fill="black")
        order.append((n, i + 1, r["name"]))
    page.save(f"/kaggle/working/sheet-{n:03}.jpg", quality=82)
with open("/kaggle/working/order.csv", "w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["page", "n", "name"])
    w.writerows(order)
print(len(rows), "crops", n + 1, "sheets", round(time.time() - start), "s")
