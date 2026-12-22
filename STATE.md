# State · 22 December 2026

**E011 complete · The reference roughly halves outside Naturalis.**
The bottleneck is now robustness to new photographic styles. The goal is reliable
identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E011](experiments/E011-independent/README.md) · 51 independent skulls.
  Mean recall over four species is 88% within Naturalis and 45% in other museums.
  Finder foxes 8/17. The silhouette challenger got 49% and 9/17 but lost both
  slender squirrels RGB had right, so RGB stays the reference. See D011.
- All eight Naturalis foxes lie on blue grid paper. Blacking out the background
  lifted museum foxes from 2/10 to 8/10 but helped neither squirrels nor finder
  foxes. Post hoc lead, not a chosen method.
- No bats outside Naturalis. Pine marten and weasel have one skull each. No
  independent phone set, novel species or calibration evidence.
- Inside Naturalis, [E009](experiments/E009-replication/README.md) is the ten-label
  comparison and [E010](experiments/E010-views/README.md) covers views.

## Setup and data

- No live jobs or cloud spend. About 17 GiB free on the Intel Mac.
- src/skullbench/ holds the shared evaluator, masks and locked 106-skull bank.
  E007, E009 and E010 replay to identical tables with it.
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [independent panel](datasets/independent-palatal.md).
- Unscored, for confirming one chosen change: 20 Smithsonian plantain squirrels
  (runs/E011/reserve.json) and 102 finder fox observations.
- E011 is committed locally and not pushed, as its brief asked for local work.

## Next prompt

Start E012. Find out what best closes the gap outside Naturalis, on the E011
panel as development data. Compare two levers with the same evaluator: a stronger
frozen image encoder, and references from several photographic styles with one
source left out at a time. Run RGB and skull-on-black for each. State download
sizes and licences before fetching any weights. Report every species, not only
the mean, and check that fox gains do not turn squirrels into foxes. Freeze one
change, then confirm it once on the unscored squirrels and finder foxes.
Keep it local. No cloud, fine-tuning, outreach or website work.
