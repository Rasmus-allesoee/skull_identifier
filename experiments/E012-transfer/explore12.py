"""After the confirmation: which ingredient mattered? Exploratory on spent skulls."""

from collections import defaultdict

import numpy as np
from confirm12 import NAME, OUT
from encode12 import BANK, INPUTS, PANEL, vectors
from score12 import RESULTS, predict, top
from suppress12 import choose, suppressed
from synth12 import stacks

from skullbench import sets
from skullbench.common import write

if __name__ == "__main__":
    if not OUT.exists():
        raise SystemExit("Run the confirmation first")
    bank, panel, fresh = (sets.load(n)[0] for n in (BANK, PANEL, NAME))
    labels, out = np.array([r["label"] for r in bank]), []
    for encoder in ("dinov2-s", "bioclip2"):
        new = vectors(encoder, PANEL) | vectors(encoder, NAME)
        plain = vectors(encoder, BANK) | new
        for m, views in stacks(encoder, bank).items():
            shrinkage, _ = choose(bank, views, labels)
            queries = {k: v[m] for k, v in new.items()}
            white = suppressed(bank, panel + fresh, views, queries, labels, shrinkage)
            for lever, features in (
                ("plain", plain),
                ("suppressed", {k: {m: v} for k, v in white.items()}),
            ):
                for style in ("naturalis", "other sources"):
                    hits, guesses = defaultdict(list), defaultdict(int)
                    for _, r, d in predict(bank, fresh, features, style, methods=(m,), pool=panel):
                        hits[r["label"]].append(d[r["label"]])
                        guesses[r["label"], top(d)] += 1
                    fox, squirrel = hits["Vulpes vulpes"], hits["Callosciurus notatus"]
                    out.append(
                        dict(lever=lever, encoder=encoder, input=m, references=style)
                        | dict(fox=sum(fox), foxes=len(fox))
                        | dict(plantain=sum(squirrel), squirrels=len(squirrel))
                        | dict(squirrel_as_fox=guesses["Callosciurus notatus", "Vulpes vulpes"])
                    )
                    print(*out[-1].values())
    assert set(INPUTS) == {r["input"] for r in out}
    write(RESULTS / "exploratory.csv", out)
