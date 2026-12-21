# State · 21 December 2026

**E006 complete · Next priority is specimen depth across collections.**
We have a working local species classifier for reviewed palatal crops.
The product goal remains reliable identification of unfamiliar skulls from
user photos with ranked suggestions, calibrated confidence and taxonomic fallback.

## Current evidence

- [E006 report and replay](experiments/E006-baseline/README.md) ·
  [Predictions](results/E006/predictions.csv) · [Collection counts](results/E006/sources.csv).
  DINOv2-S/14 plus cosine class prototypes scored 29/36 correct, 78.3% macro
  recall across ten labels. Background alone reached 39.8% macro recall.
- Nine shared labels fell from 79.6% to 57.4% macro recall across collections.
  The gap persisted at one training example per class. Bats and martens
  deserve targeted review. All foxes were on grids.
- These are development results on 3–5 specimens per label. No sealed test,
  independent phone photos, calibrated probabilities or website deployment.
  Treat source labels as provisional. See D004–D007 and docs/lessons.md.

## Local setup and constraints

- No live jobs. Intel Mac, about 21 GiB free before E006. No cloud spend.
  The isolated encoder environment .local/e006 and runs/E006 total ~345 MiB.
  Two CPU threads extracted 72 vectors in 12–14 seconds per run.
- Run make check with .venv. Use PYTHONPATH=src and the E006 replay commands
  for research. src/skullid owns offline features and prototypes. The local
  audit.json maps review keys to sources. vectors.json supports cheap replays.
  Inspect runs/E006/review.html for the mistakes and runs/E006/corners.png
  for the control. Keep the original locks and results intact.
- Use assisted review. Keep masked derivatives and marked originals on hold.
  Group all related views and reshoots before splitting. No training on sheets.
  Keep data, model weights and generated runs private.

## Sampling constraints

The local pairs index lists only two RMNH Pipistrellus pipistrellus candidates,
both already included, versus 26 total in ZMA. Martes martes has just 8 per
collection. Callosciurus notatus has 11 ZMA candidates despite zero ZMA in
E006. These are counts before exclusions, deduplication and crop review.
Report scarce cells separately when comparing training depths.

## Next prompt

Start E007. Test whether more independent specimens improve cross-collection
identification. Use the local Naturalis pair index to measure remaining depth
for the E006 species by collection. Prioritize underrepresented collection
cells and bat and marten confusions. Bound any selective pilot acquisition
before fetching, stay local and avoid bulk downloads. Recheck rights, labels,
duplicate groups and visual eligibility. Freeze the expanded development
groups before scoring. Reuse E006 features and controls where compatible.
Compare matched training depths on identical held-out specimens and report
collection-specific errors and background performance. Keep the E006 panel
replayable. Defer fine-tuning, confidence claims and website integration.
