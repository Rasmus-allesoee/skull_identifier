# State · 22 December 2026

**E013 complete · The image recipe is settled for now. The next limit is ten species.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E013](experiments/E013-size-finders/README.md) · BioCLIP 2 on the RGB crop, style learned from
  real photographs, Naturalis, museums and finds counted equally. 80% of 138 finds and 98% of
  their families, observers held out. Nested choice gives 71%, so treat that as the estimate. D013.
- The fox gain in E012 was partly bias. The Naturalis-only recipe called 18 of 35 finder martens foxes.
- Four to eight finds per species give most of the gain. Finds of one species alone do harm.
- DINOv2-S, 89 MB, reaches 73% of species and 95% of families in the same recipe, against 82% and 99%.
- Half of the remaining errors swap pine and stone marten. A new photographic world without
  references still drops finds to 48%.
- Skull length adds one or two skulls per hundred and stays off. Built and tested for later.

## Setup and data

- No live jobs or cloud spend. About 30 GiB free. runs/weights holds 2.6 GB of encoders,
  runs/features the vectors of every set.
- src/skullbench/ has the locked sets, embeddings (features.py) and style suppression (style.py).
  src/skullid/ has encoders, whitening and evidence.py for length. The frozen recipe is in
  experiments/E013-size-finders/frozen.json, fitted by prototypes() in mix13.py.
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models. The Mac has 16 GB,
  so run one large encoder at a time.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md).
- The owner approved noncommercial and unlicensed photographs for local use on 22 December 2026.
  Never publish the photographs.
- **No reserve is left.** iNaturalist has no more usable palates of martens, weasels or red squirrels.

## Next prompt

Start E014. Grow from ten labels to about 30 mammals that people in northern Europe find, such as
badger, stoat, polecat, otter, hedgehog, mole, hare, rabbit, roe deer, cat, dog, grey squirrel, brown
rat, muskrat and beaver. First count usable finds and Naturalis palates per species. Use the frozen E013
recipe with five to eight finds per species as references, and lock at least five more finders per
species for one confirmation before anything is scored. Report species, family and false alarms, how
often a species outside the list is forced into a label, and whether length starts to pay for stoat,
weasel and polecat. Promote the recipe into src/skullid with a small command that names one photograph.
