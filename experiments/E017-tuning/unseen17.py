"""The locked photographs as an archive for the training machine, without their names.

unseen17.py writes runs/E017/upload/unseen. The machine only describes them. Labels stay here until the one confirmation.
"""

import io
import tarfile

from bank17 import small
from freeze17 import LISTED, STRANGERS
from leads17 import OUT

from skullbench import sets

if __name__ == "__main__":
    place, n = OUT / "upload/unseen", 0
    place.mkdir(parents=True, exist_ok=True)
    with tarfile.open(place / "unseen.tar", "w") as tar:
        for name in (LISTED, STRANGERS):
            records, crops, _ = sets.load(name)
            for r in records:
                data = small(crops.paths[r["key"]])
                info = tarfile.TarInfo(f"{name}/{r['key']}.jpg")
                info.size, n = len(data), n + 1
                tar.addfile(info, io.BytesIO(data))
    print(n, "photographs")
