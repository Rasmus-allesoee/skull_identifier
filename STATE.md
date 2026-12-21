# State · 21 December 2026

**E007 complete · Next priority is a paired background removal test.**
Goal: reliable identification of unfamiliar skulls from user photographs,
ranked species suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E007 report](experiments/E007-depth/README.md) · [Results](results/E007/summary.csv)
  · [Remaining depth](results/E007/availability.csv). The 64 development
  specimens cover ten labels in both RMNH and ZMA. At one → two training
  specimens per label, mean cross-collection macro recall rose 51.5% → 59.1%.
  The same background corners rose 42.6% → 44.9%. Direction matters.
- Eight labels support three specimens per source. A third gave a smaller
  gain than corners. On E006's original 33 transfer targets, expanding training
  still produced 20 correct. Keep E006 replayable and E007 groups frozen.
- Pay particular attention to whiskered bats and common pipistrelles.
  With all training individuals, common pipistrelles scored 0/6. There
  are no remaining RMNH common pipistrelle pairs in the index.
- Same provider, small samples, provisional names, potential imaging
  shortcuts. No independent field benchmark or confidence calibration.
  Keep prior ink masks on hold. Do not feed review panels to models.

## Reuse and constraints

- No live research jobs or cloud spend. Intel Mac, about 20 GiB free before
  E007. The pilot added 82 MB of photos and ~10 MiB of local products.
  No additional model dependencies. Run make check with .venv and use
  .local/e006 for ONNX. See E007 report for replay commands.
- experiments/E007-depth/freeze.py reviewed() reconstructs all 64 native
  inputs. Check groups.sha256 before scoring. compare.py integrates over
  training subsets. Use new output paths for future experiments. Keep
  runs/E006 and runs/E007 caches and original data intact.
- GitHub main is public. The user explicitly authorized pushing verified
  code, docs and compact results by default. Keep all media and private
  records local and leave unrelated changes alone.

## Next prompt

Start E008. Test whether removing background helps cross-collection
identification on E007's frozen panel. Consider BiRefNet given prior success
on skull photos. Check model access, terms, disk, RAM and CPU cost before
downloading. Start with a small local feasibility check. Inspect preservation
of teeth, thin arches and openings, including bats. Compare original and
segmented crops at identical scale and training depths, keep failures in
the denominator and include a silhouette control. Separate developmental
mask choices from evaluation. No new specimen acquisition, fine-tuning,
confidence claims or website work.
