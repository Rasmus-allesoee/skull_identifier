# State · 22 December 2026

**E010 complete · Retain palatal RGB and keep view identity explicit.**
The biggest outstanding question is transfer beyond Naturalis. The goal
is reliable identification of unfamiliar skulls in user photographs, ranked
species suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E010](experiments/E010-views/README.md) · [Coverage](results/E010/coverage.csv)
  · [Paired cases](results/E010/paired.csv). Of 106 reviewed palates, 81 side
  partners reviewed, 23 usable pairs, 25 unchecked. No new individuals.
  Only four species with pairs in both collections (19 targets). At depth
  one, RGB palate 86.6%, side 76.7%, both 81.1%. Mismatched views lost
  21–29 points. Known views throughout. Preparation differs across sources.
- [E009](experiments/E009-replication/README.md) remains the ten-label
  development comparison. E008's silhouette challenger improved the mean
  at depth two but missed all three whiskered bats. See D007–D010.
  No independent phone, novel species or calibration evidence.
- Keep all views, duplicates and derivatives of one physical specimen
  together. Reuse earlier development groups only as such. Exclude prior
  selections including rejected views from fresh acquisition.

## Local setup and replays

- No live jobs, blockers or cloud spend. Intel Mac 16 GiB and ~17 GiB free
  before E010. Added 99 MB in the private preview cache and ~9 MiB in runs.
- Group freeze eec2d1f. Use .venv for make check and .local/e006 for ONNX.
  See E010 report for replay and runs/E010/pairs.jpg and shapes.jpg for
  local review. Keep earlier runs intact. No review sheets or ink derivatives
  in model inputs. Push verified code, docs and compact results to public main.
- [Source register](datasets/README.md) · [E001 overlap](results/E001/overlap.csv).
  Existing links and nominal matches need photo, label, rights and duplicate
  checks. The two collection codes so far share the same provider.

## Next prompt

Start E011. Audit whether we can build a small independent development
benchmark outside Naturalis for the current species. Check cached E001
museum and field leads first. Prioritize actual skull photographs with
credible labels, known views and independent specimens. Bound any selective
retrieval before fetching and verify rights, duplicates and identifiers.
Freeze eligible targets and competitors before scoring. Where feasible,
compare the existing RGB reference and silhouette challenger on matched
views. Report coverage gaps, preparation effects and species errors. Keep
the work local. No outreach, cloud, fine-tuning, confidence claims or website work.
