# State · 21 December 2026

**E009 complete · Keep the RGB reference and carry the combined features
as a challenger.** Next, test what a second view adds. The goal remains
reliable identification of unfamiliar skulls from user photographs with
ranked species and a calibrated higher-taxon fallback.

## Current evidence

- [E009 report](experiments/E009-replication/README.md) · [Paired cases](results/E009/paired.csv)
  · [Species](results/E009/species.csv). Train on E007's opposite collection
  only. At two individuals per species, original → original plus silhouette
  gave 58.0 → 60.7% mean recall on 39 fresh targets across nine shared
  species, all ten competitors retained. Both directions gained 2.7 points.
  Three more ZMA common pipistrelles enter the all-target results.
- Whiskered bats regressed again. Fusion missed all three at depth two.
  At full training depth the shared-species ZMA average fell. See D007–D009.
  Only palatal museum views from one provider so far. No field, calibration
  or unknown-species evaluation.
- [Coverage](results/E009/coverage.csv) · 2,042 unused candidate groups.
  No fresh RMNH common pipistrelle, ZMA pine marten or ZMA slender squirrel.
  Exclude all 57 E009 selections including holds from future fresh samples.

## Local setup and replays

- No live jobs, blockers or cloud spend. Intel Mac 16 GiB, ~18 GiB free
  before E009. Added 139 MB of photos and ~10 MiB private runs.
- E009 protocol and groups frozen at 3c243ea. Keep E006–E009 caches
  replayable. Use .venv for make check and .local/e006 for ONNX. Follow
  E009 replay commands. See runs/E009/masks0.jpg through masks2.jpg locally.
- All 36 E006 individuals have lateral files in the preview cache.
  Their usability needs review. The 28 E007 additions and 42 E009 targets
  have no cached lateral partners. Check review history first. Keep views
  together and hold marked material. Use new run paths.
- Push verified code, docs and compact results to public main by default.
  Keep images, weights, raw records and notes private.

## Next prompt

Start E010. Test how much a change of view hurts identification and whether
a second view helps. Audit cached lateral partners first. Check rights,
labels, jaw visibility, markings and usable paired depth. Bound any selective
fetch of missing partners before downloading. Keep specimen groups intact.
Freeze the feasible comparison before scoring. Compare palatal only, lateral
only and both on matched individuals and training depths. Report coverage,
collection effects and bat, marten and squirrel errors. Keep RGB as reference
and test the frozen silhouette challenger where feasible. Stay local.
No tuning on evaluation targets, cloud, confidence claims or website work.
