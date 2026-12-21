# E009 · Does adding a silhouette help on fresh skulls?

**Yes at the planned depth, with a serious bat regression.** With two
training specimens per species, mean species recall rose from 58.0% to
60.7% across the two directions. Both improved by about 2.7 percentage
points. Carry the combination forward as a challenger. Retain the original
RGB crop as the reference. The direction of the effect depends on species
and training depth.

[Protocol](protocol.md) · [Coverage](../../results/E009/coverage.csv) · [Review](review.csv)
· [Summary](../../results/E009/summary.csv) · [Species](../../results/E009/species.csv)
· [Paired predictions](../../results/E009/paired.csv) · [Errors](../../results/E009/errors.csv)

## Matched transfer

Frozen at 3c243ea before segmentation and scoring. E007's 64 individuals
provide the training bank. Each target faces all ten possible predictions
using only training individuals from the other collection. Of 42 fresh
targets, 39 represent nine species present on both sides. Three common
pipistrelles have only ZMA targets. They enter the all-target analysis.
No replacement or exclusion for poor masks.

Each cell below shows original → original plus silhouette. E007's exact
evaluator averages over all uniform training subset choices within each
species. It gives each species equal weight within a direction, then each
direction equal weight. Repeated choices add no independent specimens.

| Training per label | ZMA → RMNH (22) | RMNH → ZMA (17) | Mean, nine shared species | Change |
| --- | ---: | ---: | ---: | ---: |
| 1 | 40.2 → 41.4% | 61.4 → 69.2% | 50.8 → 55.3% | +4.5 pp |
| **2** | **44.2 → 46.9%** | **71.7 → 74.4%** | **58.0 → 60.7%** | **+2.7 pp** |
| All (2–4) | 42.6 → 51.9% | 87.0 → 79.6% | 64.8 → 65.7% | +0.9 pp |

Including the three extra ZMA targets at depth two gives 66.2 → 73.6%
on ZMA and 55.2 → 60.3% averaged over directions. At full depth the
unweighted correct counts on all 42 change from 10 → 13 of 22 RMNH and
14 → 16 of 20 ZMA. Seven gains and two losses. Both losses were whiskered
bats. ZMA's two extra correct pipistrelles explain why its total rises
despite the decline in shared-species macro recall.

## Where the gain comes from

Two training individuals per label. Each entry is expected species recall
in percent. Counts are individual targets, in RMNH / ZMA order.

| Species | n | ZMA → RMNH | RMNH → ZMA |
| --- | ---: | ---: | ---: |
| Plantain squirrel | 2 / 3 | 22.2 → 0 | 77.8 → 90.1 |
| Stone marten | 2 / 2 | 86.1 → 91.7 | 61.1 → 75.9 |
| Pine marten | 3 / 1 | 72.2 → 64.8 | 63.0 → 100 |
| Least weasel | 3 / 2 | 88.9 → 94.4 | 78.7 → 100 |
| Whiskered bat | 2 / 1 | 25.0 → 0 | 83.3 → 0 |
| Common pipistrelle | 0 / 3 | — | 16.7 → 66.7 |
| Brown long-eared bat | 3 / 3 | 2.1 → 3.7 | 48.1 → 81.5 |
| Red squirrel | 3 / 1 | 66.7 → 88.9 | 77.8 → 66.7 |
| Slender squirrel | 3 / 2 | 34.6 → 37.0 | 55.6 → 55.6 |
| Red fox | 1 / 2 | 0 → 41.7 | 100 → 100 |

- All three whiskered bats most often became common pipistrelles under
  fusion. On 9-30 every training choice produced that error. Gains on
  pipistrelles 9-32 and 9-33 hide this tradeoff in the broader average.
- Stone marten improved in both directions, including a shift from pine
  marten to stone marten on 9-10. The reverse cost appears on 9-14.
  Pine marten's ZMA result depends on one specimen.
- The two RMNH plantain squirrels most often became red squirrels.
  RMNH slender squirrel 9-46 gained 40.7 points and 9-48 lost 33.3.
  A near-flat species mean can hide large individual changes.
- **Post hoc sensitivity.** Keeping all predictions fixed, omit one shared
  species at a time from the two-example average of the species table.
  The mean gain ranges from +0.45 points without fox to +9.83 without
  whiskered bat. Omitting fox alone reverses the RMNH change to −2.15.
  Omitting pine marten reverses ZMA to −1.58. These describe leverage,
  not uncertainty intervals. No weights or rules were tuned.

## What the silhouette carries

The [E008 method](../E008-background/README.md) concatenates the unit
DINOv2-S/14 embedding of the RGB crop and that of a binary U²-NetP
silhouette at equal weight. It retains colour and tooth surfaces in the
original branch. The shape branch can change the nearest species even
when the original branch distinguishes them. Both use the same rectangle
and 224-pixel padded transform. No rotations, mask repairs or re-cropping.

A single AI visual review of all 42 pairs found filled openings on 9-24
and 9-44, a nearly solid blob on tied bat 9-30, disconnected arch material
on 9-07 and retained jaw tips on 9-50 and 9-51. These stayed in the scores.
The two RMNH whiskered bats retained visible openings yet also regressed.
The study cannot assign errors to masks, missing dental detail or background
alone. Both collections share one provider and standardized views. It gives
no estimate for phone photographs, novel species or other poses.

## Source and independence

Joined the pinned [Naturalis archive](../../datasets/README.md) to the local
pair index again. Removed prior selections including holds and grouped
catalogue suffixes. From 2,099 remaining groups, selected three per available
cell by SHA-256 order with E009 salt. Downloaded only 57 palatal photographs
(138,889,327 bytes). 2,042 candidates remain, including zero RMNH common
pipistrelles, zero ZMA pine martens and zero ZMA slender squirrels.

Checked one individual per preserved skull record, matching name, caption,
catalogue, CC0 occurrence and CC0 still image. No determiner or date in any
of the 57 records. Five of the 42 accepted records roll up subspecies.
Names are provisional collection determinations. Held 15 photos before
masking for damage, obstruction, missing crania or label risks. Inspected
originals and proposals, with native checks for ambiguous crops. Retained
partial teeth, strings and some peripheral jaw tips. No review sheets,
accession numbers or manually masked derivatives as inputs.

Checked catalogue, occurrence ID, media URL, file and crop hashes plus
3,549 reflected difference-hash comparisons involving a fresh target.
Inspected the ten closest pairs. The closest (7-30 and 9-48, 24/256 bits)
differ in arch condition and teeth. A repeated record number belonged to a
bat and a squirrel. No merge indicated. Historical aliases and correlated
preparation series remain possible. All groups are development data.

## Local replay

From the repository root with existing E006–E008 caches. Only the initial
acquisition used the explicit --fetch switch on select9.py. Missing photos
stop offline replay. Review decisions use native half-open rectangles.

```sh
export PYTHONPATH=src OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
E=experiments/E009-replication
P=.local/e006/bin/python
$P "$E/select9.py" --plan
$P "$E/select9.py"
$P "$E/freeze9.py"
$P "$E/encode9.py"
$P "$E/score9.py"
```

With the local vectors cached, only score9.py is necessary. It checks
training file hashes, group identity and model versions. Earlier caches
reproduced 192 predictions per arm on E007. The fresh run took about
71 seconds for 42 masks and 84 embeddings including loading and previews.
Local comparisons are in runs/E009/masks0.jpg through masks2.jpg.
The paired table reports fraction correct over training choices and modal
prediction. Errors lists nonzero wrong-label frequencies. These frequencies
describe training subset variation. They have no confidence interpretation.
