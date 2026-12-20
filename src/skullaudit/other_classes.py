"""Cross-check non-mammal Naturalis archives for skull preparations with CC0 media."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from skullaudit.naturalis import archive_rows, download, pair_candidates


def main():
    report = {}
    for name in ("aves", "pisces", "amphibia-and-reptilia"):
        path = download(name)
        stats = Counter()
        pairs = list(pair_candidates(archive_rows(path, stats)))
        report[name] = dict(
            stats=stats, paired=len(pairs), sha256=hashlib.sha256(path.read_bytes()).hexdigest()
        )
        print(name, stats, len(pairs), flush=True)
    Path("runs").mkdir(exist_ok=True)
    Path("runs/other_classes.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
