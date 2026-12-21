# State · 21 December 2026

**E008 complete · Keep the original crop baseline.** The next question is
whether silhouette features add useful information on fresh specimens.
The goal remains reliable identification of unfamiliar skulls from user
photos, with ranked species and a calibrated higher-taxon fallback.

## Current evidence

- [E008 report](experiments/E008-background/README.md) · [Paired cases](results/E008/paired.csv)
  · [Model scan](experiments/E008-background/models.md). With two training
  individuals per label, mean cross-collection macro recall was 59.1% for
  originals, 56.2% for black cutouts, 50.9% for grey and 52.9% for silhouettes.
  All 64 E007 individuals remained in the comparison.
- Equal-weight concatenation of normalized original and silhouette features
  reached 65.2% after inspecting results. Concentrated gains on RMNH targets,
  losses on whiskered bats. This is exploratory. Keep D007–D008 in force.
- [E007 availability](results/E007/availability.csv) has 2,099 remaining
  candidates before review, zero RMNH common pipistrelles. The opposite-source
  protocol is still within one provider. No independent field benchmark,
  calibration or unknown-species evaluation yet.

## Local setup and replays

- No live research jobs or cloud spend. Intel Mac 16 GiB, ~18 GiB free before
  E008. The pilot and evaluation used ~462 MiB. BiRefNet Lite at 1024 exceeded
  CPU and RAM thresholds. Dynamic remains untested. U²-NetP is practical.
- Open runs/E008/review.html locally. See inspection.csv in the E008 folder
  for arch failures and other examples. Teal is the inspection colour only.
  All images, masks, weights and generated runs remain private.
- Use make check with .venv and .local/e006 for ONNX. Follow the E008 report
  for commands. Keep E006–E008 groups and vectors replayable. Use new paths
  for further work. Never use review sheets or identifiers as model inputs.
- Verified code, documentation and compact results go to public main by
  default. Preserve unrelated work and review outgoing files.

## Next prompt

Start E009. Test the frozen E008 original + silhouette feature combination
against the original DINOv2 baseline on fresh development specimens. Check
remaining source coverage and bound selective acquisition before fetching.
Freeze the new targets and label set before scoring. Keep training depth,
view and target groups matched. Report both collection directions, species
gains and regressions, especially bats, martens and squirrels. Keep mask
failures in the denominator. No tuning on the new targets, cloud or website work.
