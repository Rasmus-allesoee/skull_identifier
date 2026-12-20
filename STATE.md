# State · 20 December 2026

**Discovery complete for E001.** No trained baseline, release, sealed test
or cloud resources created. The website is unchanged. No jobs in flight.

- Read [E001](experiments/E001-global-audit.md) and the [source inventory](datasets/README.md).
  Best lead is 10,676 CC0 candidate image pairs under 539 source names.
  All 48 sampled Naturalis images decoded. Sheets include identification
  cards, scales and sometimes very small specimens.
- The [overlap table](results/E001/overlap.csv) identifies six exact names
  with at least ten paired museum records and ten eligible field observations.
  The latter are unreviewed and include non-skull material.
- Local artifacts include runs/pairs.csv, runs/pairs.jpg, runs/review.jsonl
  and data/raw/. Regenerate with make naturalis, make inspect or make survey.
  Keep the live-source cache separate from future refreshes.
- Unresolved work includes species reconciliation, real specimen independence,
  image quality and collection permissions. See docs/decisions.md for scope.

## Next prompt

Start E002. Use a small stratified sample of Naturalis pairs to measure how
reliably we can crop the cranium, preserve teeth and remove identification
text. Include small bats and rodents, both source collections and mustelid
lookalikes. Keep it local, review failure examples and estimate usable yield
before scaling. Do not train on the review sheets.
