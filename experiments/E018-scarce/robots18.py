"""Read robots.txt of every candidate source before anything else is asked of it.

One line a host: what a plain visitor may read, how long to wait, and whether AI agents or training are refused.
"""

import csv
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path("runs/E018/robots")
AI = re.compile(r"claude|anthropic|gptbot|ccbot|google-extended|chatgpt|bytespider|ai-train|ai2bot|cohere", re.I)


def groups(text):
    """Rules by agent. Neighbouring User-agent lines share the rules that follow them."""
    found, names, fresh = {}, [], True
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if ":" not in line:
            continue
        key, value = (x.strip() for x in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            names = names + [value.lower()] if fresh else [value.lower()]
            fresh = True
            found.setdefault(value.lower(), [])
        elif names:
            fresh = False
            for n in names:
                found[n].append((key, value))
    return found


def read(host):
    path = ROOT / f"{host}.txt"
    if not path.exists():
        cmd = ["curl", "-sSL", "-m", "25", "-w", "\n#status %{http_code}", f"https://{host}/robots.txt"]
        done = subprocess.run(cmd, capture_output=True)
        path.write_bytes(done.stdout or b"#status 000 " + done.stderr)
    text = path.read_text(errors="replace")
    status = text.rsplit("#status ", 1)[-1][:3]
    if status != "200" or "<html" in text[:600].lower():
        return dict(host=host, status=status, everyone="no file", wait="", ai="")
    rules = groups(text)
    star = rules.get("*", [])
    no = [v for k, v in star if k == "disallow" and v]
    wait = [v for k, v in star if k == "crawl-delay"]
    ai = sorted(n for n, r in rules.items() if AI.search(n) and ("disallow", "/") in r)
    signal = re.findall(r"content-signal:.*", text, re.I)
    everyone = "closed" if "/" in no else f"{len(no)} paths closed" if no else "open"
    return dict(host=host, status=status, everyone=everyone, wait=" ".join(wait), ai=" ".join(ai + signal)[:160])


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    hosts = [h for h in Path(sys.argv[1]).read_text().split() if not h.startswith("#")]
    with ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(read, hosts))
    w = csv.DictWriter(sys.stdout, ["host", "status", "everyone", "wait", "ai"], delimiter="\t")
    w.writeheader()
    w.writerows(rows)
