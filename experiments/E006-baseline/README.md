# E006 · First palatal species baseline

**Keep frozen DINOv2-S/14 as the reference and increase specimen depth.**
A classifier using the whole palatal crop identified 29 of 36 held-out
specimens. A classifier seeing only the top background corners identified
13. The gain persists without foxes. Changing collections hurt performance.
No confidence calibration, unseen-species rejection or field test yet.

[Frozen protocol](protocol.md) · [Predictions and rankings](../../results/E006/predictions.csv) · [Summary](../../results/E006/summary.csv) · [Confusion counts](../../results/E006/confusion.csv) · [Source counts](../../results/E006/sources.csv)

## Comparison

Commit aadf4d2 fixed the development sample, rules and folds before extraction.
The encoder sees only RGB pixels. Its 384-dimensional CLS vector represents
each crop. Within each fold, the classifier averages unit vectors for each
training label and ranks the normalized class averages by cosine similarity
to the held-out specimen. No encoder updates or parameter search. Each method
uses the same held-out specimens. The majority label comes from training only.

Each cell gives **macro accuracy** (mean of per-species recalls over all
out-of-fold predictions) and **correct specimens**. Rows reuse specimens.

| Protocol | Training majority | Background | Whole crop |
| --- | ---: | ---: | ---: |
| 10 labels, three folds | 7.0% · 3/36 | 39.8% · 13/36 | **78.3% · 29/36** |
| Remove fox, same folds | 7.8% · 3/33 | 33.1% · 10/33 | **75.9% · 26/33** |
| 9 shared labels, same folds | 7.8% · 3/33 | 44.3% · 13/33 | **79.6% · 27/33** |
| Same 9, opposite collection only | 6.7% · 3/33 | 38.1% · 12/33 | **57.4% · 20/33** |

The pooled crop accuracy was 80.6% by specimen. The crop alone was right
on 18 cases, background alone on two, both on 11 and neither on five.
All three foxes were on a blue grid. Both classifiers got all three right.
The corner control retains texture, colour, aspect ratio and resolution
cues. It is a warning about shortcuts. It cannot measure what fraction of
the crop classifier's decisions came from anatomy. The true label ranked
second five times and third twice. Ten possible labels make this a very
easy shortlist task compared with the intended open-world identifier.

## Errors and source balance

| Museum label | RMNH | ZMA | Correct | Wrong top choices in pooled folds |
| --- | ---: | ---: | ---: | --- |
| Callosciurus notatus | 3 | 0 | 2/3 | Sciurus vulgaris |
| Martes foina | 2 | 2 | 4/4 | — |
| Martes martes | 2 | 1 | 2/3 | Mustela nivalis |
| Mustela nivalis | 4 | 1 | 5/5 | — |
| Myotis mystacinus | 2 | 1 | 1/3 | Pipistrellus pipistrellus twice |
| Pipistrellus pipistrellus | 2 | 2 | 2/4 | Myotis mystacinus, Plecotus auritus |
| Plecotus auritus | 2 | 1 | 3/3 | — |
| Sciurus vulgaris | 2 | 3 | 5/5 | — |
| Sundasciurus tenuis | 1 | 2 | 2/3 | Sciurus vulgaris |
| Vulpes vulpes | 2 | 1 | 3/3 | — |

Pooled crop hits were 17/22 RMNH and 12/14 ZMA. Removing the RMNH-only
Callosciurus gives identical coverage for the two nine-class comparisons.
Training on ZMA and evaluating RMNH gave 11/19. Reversing gave 9/14.
Martes foina fell from 4/4 to 1/4, including two squirrel predictions.
Both collections come from Naturalis. Different sample counts, preparation,
pose and imaging can all contribute. A single miss moves recall by 20–33
percentage points for a species. These rates are descriptive.

**Exploratory follow-up after scoring.** To match depth, use just one
training specimen per label in each nine-class comparison. For each query
average over all possible independent uniform choices within each training
class. The [exact calculation](depth.py) conditions on each true-class draw
and multiplies the fractions of rival draws it beats. [Expected macro
accuracy](../../results/E006/one_shot.csv) fell from 70.4% to 57.7% for
crops and from 40.8% to 37.9% for corners. A gap remains at equal depth.
Collection effects and which individuals are available still covary.

## Data card and limits

- [Naturalis Mammalia](../../datasets/README.md), E001 snapshot SHA-256
  pinned in prepare.py. Of 52 prior palatal candidates, 36 belonged to
  labels represented at least three times. One reviewed crop per group.
  Group IDs combine the earlier experiment number and local review ID.
  Keep all other views and derivatives with the same catalogue in future.
- Rebuilt warm E002 boxes directly from cached original files. Matched
  catalogue, caption, URL, source checksum, single preserved specimen,
  skull preparation and scientific name. All 36 record and media entries
  indicate CC0 1.0. The archive lacks an identification qualifier column.
  No identification dates and just one named determiner. Use the museum's
  binomials as provisional targets. Four subspecies records rolled up,
  including modestus under [Sundasciurus tenuis](https://www.mammaldiversity.org/taxon/1001595/).
  Historical squirrel cards use older names. No independent taxonomic
  determination or complete synonym reconciliation.
- One AI review of source previews, crops and corner controls. Five margin
  trims in panel6.py remove peripheral material, including blank card edges.
  Some fox jaw tips remain. Only top corners were used after lower corners
  showed peripheral bone. No visible identifiers in selected inputs. No
  review images, masks, filenames, metadata or benchmark truth fed to DINO.
- Checked occurrence and normalized catalogue IDs, URLs, source and crop
  hashes. Compared 630 crop pairs via 256-bit difference hashes including
  reflections and 180° rotation. Closest pair 2-07p and 3-07p differed by
  25 bits. Distinct squirrel cards, dentition and bulla details support
  keeping them separate. No candidate merge. Historical aliases, reshoots
  and public-image exposure during pretraining cannot be ruled out.
- Development only. Never pool these protocols as independent evidence.
  No website uploads, cloud work or photo downloads. No deployment clearance.

## Local replay

From the repository root with Python 3.12, the existing E001 archive, pairs
CSV, E002/E003 manifests and preview cache including the E005 panel. Use
the normal audit environment plus an isolated optional encoder environment.
The first block needs network only on initial setup. Use the pinned
[ONNX export](https://huggingface.co/onnx-community/dinov2-small/tree/8b1f705a3a7f6f062f6bdd21986c1583d3ef105d)
of [DINOv2-Small](https://huggingface.co/facebook/dinov2-small).
We did not compare other weights. [DINOv3-S](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m)
requires access terms and was deferred.

```sh
E=experiments/E006-baseline
mkdir -p runs/E006
.venv/bin/python -m venv .local/e006
.local/e006/bin/python -m pip install --no-cache-dir --only-binary=:all: -r "$E/requirements.txt"
curl -fLsS --max-filesize 90000000 --max-time 120 \
  https://huggingface.co/onnx-community/dinov2-small/resolve/8b1f705a3a7f6f062f6bdd21986c1583d3ef105d/onnx/model.onnx \
  -o runs/E006/dinov2.onnx
```

```sh
E=experiments/E006-baseline
export PYTHONPATH=src
.venv/bin/python "$E/prepare.py"
.venv/bin/python "$E/panel6.py"
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .local/e006/bin/python "$E/extract.py"
.venv/bin/python "$E/score6.py"
.venv/bin/python "$E/depth.py"
.venv/bin/python "$E/review.py"
```

Preparation writes private audit.json and crops. Panel review writes folds,
distances and corner previews. Extraction verifies the locked input and model
hashes, then writes vectors.json. Scoring overwrites the compact results.
Open runs/E006/review.html locally for mistakes first. Reuse vectors for
scoring only with the same encoder and transform. Missing or changed inputs
should be investigated before regenerating a lock.

Two local Intel CPU runs took 11.52 and 13.13 seconds for 72 embeddings per
run including checks and model initialization. Original vectors and primary
tables reproduced byte for byte. Approximately 345 MiB including the isolated
environment, weights and review products. No timing claim for other machines.
