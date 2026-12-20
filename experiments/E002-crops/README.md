# E002 · Can paired Naturalis sheets be cropped safely?

20 December 2026 · Development sample only · [Summary](../../results/E002/summary.csv) · [Per-view checks](../../results/E002/views.csv)

**Keep the cropper for assisted review only.** A warm-colour preference recovered
teeth but gained just one usable view and no extra complete pairs. It still selects
a box labelled with the species name in both photographs of one fox. No model
was trained. Never use review grids, complete sheets or unchecked crops as inputs.

## Sample and review

Use the [E001 Naturalis archive](../../results/E001/naturalis.json) and its paired
catalogue filter. Select 12 complete pairs from each collection. Within each
collection and species take the lowest SHA-256 of `E002:` plus catalogue number.
The frame contains three small bat species, three rodents, both Martes species,
stoat, least weasel, fox and badger per collection. The third rodent differs by
collection (RMNH yellow-necked mouse, ZMA Siberian chipmunk). See [sample.py](sample.py).
These 24 catalogue numbers are proxies for distinct individuals. They are a
deliberate stress sample. Do not extrapolate to the whole collection.

I marked [approximate boxes](boxes.csv) from gridded original sheets before
viewing predictions. Coordinates are left, top, right, bottom on a 320 × 240
normalized frame. Include visible cranial material, teeth and associated jaws,
exclude separate lower jaws where possible. Zeroes denote no cranium (pair 18).
The width estimate maps the marked rectangle back to source pixels. The two
file suffixes are l for lat and p for pal. Some lat images are dorsal or oblique.

After reviewing every panel and enlarging ambiguous examples, I recorded
[visual ratings](ratings.csv). These are single-reviewer judgments, without
expert confirmation. Geometry cutoffs and quality criteria are exploratory.

- A hit covers at least 95% of the reference rectangle and has intersection
  over union at least 0.50. This penalizes a crop that keeps the whole sheet.
  It cannot establish pixel-perfect preservation of individual teeth.
- Count upper dentition only where discernible in the source. Retention means
  the visible upper dental region remains in frame. It does not imply a full
  tooth complement, sharp focus or diagnostic detail. Missing proposals count
  as failures. Exclude jaw-only material, unclear teeth and obscured views
  from this denominator. Check 20p shows why separate measures matter. The
  warm crop retained the teeth but only 87.5% of a loose box including space
  above the cranium. Keep the geometric failure in the reported yield.
- Marks include readable label or barcode fragments, a logo, writing on bone
  and possible ink. Blank card margins and plain grid lines are allowed.
  Marks are counted on returned crops, including wrong objects. A missed crop
  is never a clean success. No OCR guarantee or text-removal model is implied.
- A usable view must hit, have no flagged marks, retain visible upper dentition
  when present, and avoid severe damage or ambiguity. Hold out the tiny tied
  fragments (04), damaged mouse braincase (09) and incomplete fox (21).
  Pair 18 contains a lower jaw and a small fragment, no complete cranium.
  Usability is a triage judgment, not permission to train or proof of identity.

## Methods and outcomes

Both methods see pixels only. The baseline uses a colour mask, morphological
closing and the largest eligible nonrectangular component on a 480 px preview,
then pads the box at native resolution. After seeing baseline errors I added a
warm-colour preference, tighter rectangularity filter and a warm-only mask on
dense backgrounds. The second method is tuned on this sample.

| Outcome | Baseline | Warm |
| --- | ---: | ---: |
| Proposals | 47/48 | 46/48 |
| Cranium hits | 38/46 | 41/46 |
| Visible upper dental regions retained | 32/40 | 36/40 |
| Proposals with residual marks | 17/47 | 16/46 |
| Usable views | 23/48 | 24/48 |
| Usable with visible upper teeth | 21/48 | 22/48 |
| Specimens with at least one usable view | 16/24 | 17/24 |
| Both views usable | 7/24 | 7/24 |

| Warm subset | Hits | Usable views | Both views | Median reference width |
| --- | ---: | ---: | ---: | ---: |
| Bats | 12/12 | 7/12 | 2/6 | 243 px |
| Rodents | 10/12 | 6/12 | 1/6 | 642 px |
| Mustelids | 13/14 | 9/16 | 3/8 | 612 px |
| Fox and badger | 6/8 | 2/8 | 1/4 | 684 px |
| RMNH | 22/24 | 14/24 | 5/12 | 628 px |
| ZMA | 19/22 | 10/24 | 2/12 | 594 px |

Of 41 warm hits, nine have clear writing on bone, two have possible ink and
two include tag text. This leaves 28 unmarked hits, four of which fail the
source-quality check. All 17 specimens with usable views have a usable pal
image. Seven also pass on lat. Requiring teeth on both sides leaves five pairs.
Retain view-specific eligibility. A rule requiring both angles would discard
ten otherwise useful specimens.

## Failure analysis

- 11l and 12l recovered skulls on pale backgrounds, but both have ink or possible
  ink. Only 12p became newly usable. The warm method abstained on both 09 images.
- 14l and 17l retain numbers on the mandible. Tighter rectangular cropping
  could also remove real teeth. Prefer an unmarked alternate view or manual review.
- Both methods mistake the isolated mandible in 18 for a skull. Both include
  label edges on badger 22 and select the species-labelled box for fox 23.
  A warm object can be cardboard. Colour alone is insufficient.
- For E003, test rejecting cards, jaw-only material and ink on a fresh panel.
  Track false acceptance separately from useful views lost. Keep this panel
  for development. Do not scale until the gate is checked independently.

## Local replay

From the repository root after `make setup` and `make naturalis`, use the
following commands. The first reuses local files and fetches missing photos
from Naturalis. The remaining steps run offline. The digest binds the reviewed
IDs to source metadata and exact bytes. If inputs drift, review them anew.

```sh
D=experiments/E002-crops
.venv/bin/python "$D/sample.py"
.venv/bin/python "$D/reference.py"
.venv/bin/python "$D/review.py"
.venv/bin/python "$D/review.py" --refine
.venv/bin/python "$D/score.py"
.venv/bin/python "$D/examples.py"
```

Local contact sheets and manifest live in `runs/E002/`. Compare summary.csv and
views.csv there with the published E002 tables. Re-score only these reviewed
methods with the frozen ratings. Any changed algorithm needs a new visual review.
