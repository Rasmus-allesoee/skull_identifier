"""Captions of the open web that speak of a skull and name an animal, on a processor machine.

Reads two public lists of image addresses with their captions and never an image. Keeps a row when
the caption, or a description a model wrote of the picture, mentions a skull and the caption names an animal.
"""

import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor

subprocess.run("pip install -q -U huggingface_hub pyarrow", shell=True, check=True)
import pyarrow.compute as pc  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from huggingface_hub import HfApi, HfFileSystem  # noqa: E402

from skullaudit.words import ANIMAL, SKULL  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
LISTS = dict(
    coyo=("kakaobrain/coyo-700m", "data/part-", ("url", "text", None)),
    recap=("UCSC-VLAA/Recap-DataComp-1B", "data/train_data/train-", ("url", "org_caption", "re_caption")),
)
start = time.time()


def scan(job):
    name, path = job
    repo, _, (url, text, seen) = LISTS[name]
    for attempt in range(5):
        try:
            kept, total = [], 0
            with HfFileSystem().open(f"datasets/{repo}/{path}", block_size=2**24) as f:
                file = pq.ParquetFile(f, pre_buffer=True)
                for g in range(file.num_row_groups):
                    t = file.read_row_group(g, columns=[c for c in (url, text, seen) if c])
                    total += t.num_rows
                    words = pc.fill_null(t[text], "")
                    skull = pc.match_substring_regex(words, SKULL, ignore_case=True)
                    if seen:
                        about = pc.match_substring_regex(pc.fill_null(t[seen], ""), r"\bskulls?\b|\bcranium", ignore_case=True)
                        skull = pc.or_(skull, about)
                    t = t.filter(skull)
                    if t.num_rows:
                        t = t.filter(pc.match_substring_regex(pc.fill_null(t[text], ""), ANIMAL, ignore_case=True))
                    for r in t.to_pylist():
                        kept.append(dict(list=name, url=r[url], text=(r[text] or "")[:400], seen=(r[seen] or "")[:300] if seen else ""))
            return path, total, kept
        except Exception as e:  # the hub drops connections now and then
            why = repr(e)[:200]
            time.sleep(20 * (attempt + 1))
    return path, 0, [dict(list=name, error=why, url=path)]


if __name__ == "__main__":
    jobs = []
    for name in SETTINGS["lists"]:
        repo, prefix, _ = LISTS[name]
        files = sorted(f for f in HfApi().list_repo_files(repo, repo_type="dataset") if f.startswith(prefix) and f.endswith(".parquet"))
        jobs += [(name, f) for f in files]
    jobs = jobs[SETTINGS["part"] :: SETTINGS["parts"]][: SETTINGS["most"]]
    print(len(jobs), "files", flush=True)
    rows = found = failed = 0
    with open("/kaggle/working/captions.jsonl", "w") as out, ProcessPoolExecutor(SETTINGS["workers"]) as pool:
        for n, (_, total, kept) in enumerate(pool.map(scan, jobs), 1):
            rows += total
            for k in kept:
                failed += "error" in k
                found += "error" not in k
                out.write(json.dumps(k, ensure_ascii=False) + "\n")
            if n % 10 == 0 or n < 4:
                out.flush()
                print(n, "files", round(rows / 1e6, 1), "M captions", found, "kept", failed, "failed", round(time.time() - start), "s", flush=True)
    print("done", rows, found, failed, round(time.time() - start), "s", flush=True)
