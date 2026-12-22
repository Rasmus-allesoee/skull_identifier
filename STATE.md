# State · 22 December 2026

**E012 complete · BioCLIP 2 with style suppression is the challenger to beat.**
The bottleneck is now species that look alike and species we cannot test outside Naturalis.
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E012](experiments/E012-transfer/README.md) · One frozen change, one confirmation on 49
  unseen skulls. Finder foxes 4/29 to 23/29, plantain squirrels 3/20 to 18/20, no false foxes.
  The squirrel gain is not proof, since slender squirrels are called plantain too. See D012.
- Exploratory on the same skulls: BioCLIP 2 on the RGB crop, suppressed, Naturalis references
  only, gets 27/29 foxes. It scores 91% inside Naturalis and the right family for 50 of
  51 panel skulls. Simplest strong recipe so far.
- Skull length splits slender (34–39 mm) from plantain squirrels (44–56 mm) for 36 of 37
  skulls. No encoder sees size.
- Outside Naturalis we still have one or two skulls each of pine marten, stone marten and
  weasel, and no bats. No phone set, novel species or calibration evidence.

## Setup and data

- No live jobs or cloud spend. About 17 GiB free. runs/E012 holds 2.8 GB of weights.
- src/skullid/ has the pinned encoders and whitening. src/skullbench/sets.py loads the three
  locked image sets: 106 references, 51 panel skulls and 49 former confirmation skulls.
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models. The Mac has 16 GB,
  so run one large encoder at a time.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md).
- **No reserve is left.** Any new claim needs fresh skulls. iNaturalist shows about 74 pine
  marten, 24 stone marten, 24 red squirrel and 1,000 fox bone observations under noncommercial
  licences, against 9, 2, 1 and 167 open ones. Using them needs the owner's decision.

## Next prompt

Start E013 on BioCLIP 2 with style suppression. First, add optional skull length as a second
input and measure what it gains for squirrels, martens and weasels when the length is exact,
rough or missing. Naturalis lengths need a scale on the original photographs, so check that
first. Second, build a fresh finder test covering martens, weasels and squirrels as well as
foxes, from open licences and any others the owner approves, with whole observers kept
together. Compare the RGB and skull-on-black recipes there and freeze one. Report species and
family, and test every added source both left in and left out.
