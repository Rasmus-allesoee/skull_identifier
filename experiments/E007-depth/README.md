# E007 · Does a second individual help across collections?

**Yes in this balanced pilot.** Adding a second training individual per species
raised expected macro accuracy by 7.6 percentage points across the same
64 targets. Corners gained 2.2 points. The benefit was smaller for a third
individual in the supported subset. On the original 33 E006 transfer targets,
unbalanced expansion fixed four mistakes and introduced four others.
Keep a balanced sampling strategy and test background removal on this panel
before a larger acquisition.

[Protocol](protocol.md) · [Availability](../../results/E007/availability.csv) · [Results](../../results/E007/summary.csv) · [Specimens](../../results/E007/specimens.csv) · [Confusions](../../results/E007/confusion.csv)

## Matched comparison

Frozen at faa3ab7 before scoring. Each individual is a target once per
protocol, trained exclusively on the opposite collection. Each cell below
is mean species recall averaged over every uniform training subset at that
depth. The last column per method weights the two directions equally.

| Training individuals per species | Crop → RMNH | Crop → ZMA | Crop mean | Corners → RMNH | Corners → ZMA | Corner mean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 44.4% | 58.5% | 51.5% | 42.4% | 42.9% | 42.6% |
| 2 | 52.5% | 65.6% | 59.1% | 46.4% | 43.3% | 44.9% |
| All available (2–4) | 50.0% | 69.2% | 59.6% | 46.7% | 43.3% | 45.0% |

Majority reached 10% macro throughout. A 1→2 gain in both directions
exceeded the mean corner gain, meeting the decision criterion. Collection
asymmetry persists. These draws share targets and training specimens.
They remove random subset selection noise but provide no additional
independent evidence about future specimens.

- **Eight-label subset.** Exclude common pipistrelle and fox because one
  collection has only two of each. Across the same 53 targets, crops scored
  55.5%, 64.2% and 66.1% at depths 1, 2 and 3. Corners scored 41.2%,
  45.3% and 48.6%. The third crop gain was smaller than the corner gain.
- **Fixed original targets.** Preserve E006's nine shared labels, training
  on all available opposite-source examples before and after expansion.
  Crop hits changed from 11 to 10 of 19 RMNH and 9 to 10 of 14 ZMA.
  Background rose from 12 to 14 of 33 overall. All original individual
  predictions match E006. The E006 report pooled species recalls across
  collections. E007 gives each direction equal weight.
- **Exploratory aspect check.** Using only the corner mosaic's normalized
  width and height in the same classifier yielded 19.0% and 18.0% at depths
  1 and 2 ([table](../../results/E007/aspect.csv)). Aspect contains signal.
  This simple classifier could not reproduce corner performance. It cannot
  separate effects of texture, lighting, padding or resolution on DINOv2.

## Where the errors went

With all available training specimens, the crop classifier got 16/31 RMNH
and 22/33 ZMA targets right. Corners got 14/31 and 14/33 respectively.
Each row shows the full-training results by target collection.

| Label | RMNH correct | ZMA correct |
| --- | ---: | ---: |
| Callosciurus notatus | 1/3 | 2/3 |
| Martes foina | 1/3 | 2/4 |
| Martes martes | 3/3 | 3/4 |
| Mustela nivalis | 4/4 | 3/3 |
| Myotis mystacinus | 0/4 | 4/4 |
| Pipistrellus pipistrellus | 0/2 | 0/4 |
| Plecotus auritus | 1/3 | 1/3 |
| Sciurus vulgaris | 3/3 | 3/3 |
| Sundasciurus tenuis | 1/3 | 2/3 |
| Vulpes vulpes | 2/3 | 2/2 |

All four RMNH whiskered bats became common pipistrelles, and all four ZMA
common pipistrelles became whiskered bats. The ZMA whiskered bats include
small tied specimens. The RMNH animals generally occupy more pixels and
differ in preparation. Such cues could compete with dental detail. Three
stone martens became pine martens. The two marten labels benefited in
both directions from 1→2 whereas common pipistrelle did not. The apparent
depth benefit is not universal.

## Acquisition and review

The local Naturalis pair index matched a fresh join of the pinned E001
archive. For each of 20 species/collection cells, exclude prior URL lists
from E003, both earlier manifests and E005, collapse catalogue suffix .a,
then sort by salted catalogue digest and take the fixed quota. Of 2,183
indexed pairs, 2,133 previously unseen candidate groups remained before
and 2,099 after selection. These are counts of candidates. RMNH has zero
remaining common pipistrelles. Pine marten has four RMNH and three ZMA
remaining. [Availability](../../results/E007/availability.csv) gives every cell.

Downloaded only the 34 selected palatal files, 81,902,024 bytes total,
including 12 bats and nine martens. No substitutions. Inspected sources,
proposals, recrops, ambiguous details and background corners. [Review](review.csv)
records native half-open overrides. Held six for ink, damage, obstruction
or unclear aspect. The 28 additions include ten bats and seven martens.
Some old and new views retain peripheral jaw tips, strings, missing teeth,
broken arches or grids. No visible identifiers in model inputs. No masked
derivatives or review panels used as features.

The source is [Naturalis Mammalia](../../datasets/README.md). Required a
single preserved skull record, CC0 1.0 occurrence and still image, matching
pal caption, scientific name and catalogue linkage. All new records lack
determiner and determination date. Four subspecies records rolled up to
binomials. Historical cards sometimes use older names. Labels remain
provisional after one AI review. No independent taxonomic redetermination.

Checked normalized catalogues, URLs, occurrence IDs, source and crop hashes,
and all 2,016 pairwise reflected difference hashes. Closest groups 7-29 and
7-30 were 20/256 bits apart with distinct dentition, arch condition and
catalogues. The two boxed pine martens 7-11 and 7-12 have separate tags
and distinct dentition. No duplicate merge. Reshoots and historical aliases
remain possible. Shared series can correlate even distinct individuals.
Both collections are from one provider. No phone-photo or unseen-label claim.

## Reproduction

Run offline from the root with E006 cache and environments intact. Only
the original pilot used the explicit --fetch switch on pilot.py. Without
that switch missing files stop the replay. Use the existing frozen hashes.

```sh
export PYTHONPATH=src
E=experiments/E007-depth
.venv/bin/python "$E/pilot.py" --plan
.venv/bin/python "$E/pilot.py"
.venv/bin/python "$E/freeze.py"
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .local/e006/bin/python "$E/encode7.py"
.venv/bin/python "$E/compare.py"
.venv/bin/python "$E/aspect.py"
```

pilot.py writes private records and inspection sheets. freeze.py reconstructs
native pixels, records availability and emits the panel hash. Encoding checks
it before 56 new passes. Reuse runs/E007/vectors.json for offline scoring
with the same transforms. E006 stays separate. No extra model dependencies.

For each query compare.py enumerates subsets per label, computes E006 cosine
prototypes and multiplies independent per-rival win fractions conditional on
each possible prototype. Ties resolve alphabetically. The specimen table
gives expected hit frequencies over training choices and the most frequent
prediction for primary and fixed-target comparisons. Confusion rows give
expected counts, omitting zeros. At full depth the predictions are
deterministic. Frequencies are not calibrated species probabilities.
