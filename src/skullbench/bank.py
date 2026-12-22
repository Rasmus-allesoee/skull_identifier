"""Reviewed Naturalis palatal reference bank, frozen after E009.

One JSON file replaces the chain of per-experiment caches. Each specimen carries
its label, collection, original identifiers, crop hashes and unit-ready RGB and
RGB + silhouette vectors. Built by experiments/E011-independent/bank.py.
"""

import json
from pathlib import Path

from skullbench.common import digest

PATH = Path("runs/bank/naturalis-palatal-v1.json")
LOCK = Path("datasets/naturalis-palatal-v1.sha256")


def load(path=PATH, lock=LOCK):
    """Return records and a features dict keyed by specimen, or fail on drift."""
    raw = path.read_bytes()
    if digest(raw) != lock.read_text().split()[0]:
        raise ValueError("Reference bank drift")
    records = json.loads(raw)
    if len({r["key"] for r in records}) != len(records):
        raise ValueError("Repeated specimen")
    features = {r["key"]: r.pop("features") for r in records}
    return records, features
