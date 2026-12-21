# E008 · Background removal across collections

**Keep the original crops.** On the 64 frozen E007 individuals, black-background
cutouts lost 2.9 percentage points of expected macro recall at two training
examples per species. The grey variant lost 8.1. A separate exploratory
combination of original and silhouette features merits a fresh test.

[Protocol](protocol.md) · [Directional results](../../results/E008/summary.csv) · [Paired cases](../../results/E008/paired.csv) · [Confusion](../../results/E008/confusion.csv) · [Inspection](inspection.csv)

## Paired results

Commit 73e5723 froze preprocessing before segmentation on E007. Every method
uses the same 31 RMNH and 33 ZMA targets and opposite-collection training
sets. E007's exact evaluator averages over all class-balanced subset choices.
Average per-species recalls within each direction, then weight both directions
equally. No encoder updates. DINOv2 sees the identical crop rectangle at
224 square with original aspect and black padding. A binary mask changes only
the specified pixels. Grey fill is inside the native rectangle, so the black
padding can reveal aspect. Silhouettes include holes and mask artifacts.

| Input | One per label | Two per label | All available (2–4) |
| --- | ---: | ---: | ---: |
| Training majority | 10.0% | 10.0% | 10.0% |
| Original upper corners | 42.6% | 44.9% | 45.0% |
| Original crop | 51.5% | **59.1%** | 59.6% |
| Cutout on black | 48.5% | 56.2% | 58.3% |
| Cutout on grey | 45.6% | 50.9% | 49.2% |
| White silhouette on black | 44.9% | 52.9% | 65.4% |

At depth two, crop → cutout changed RMNH targets from 52.5% to 51.9%
and ZMA targets from 65.6% to 60.4%. Expected correctness improved for
16 specimens, declined for 19 and tied for 29. Stone marten fell from
41.9% to 23.3%, common pipistrelle from 14.4% to 2.8%, and slender squirrel
rose from 49.2% to 67.9%. With all examples the cutouts corrected four
mistakes and introduced five (38/64 → 37/64). The eight-label depth-three
check gave 66.1% original, 65.6% cutout and 67.0% silhouette. Never combine
these repeated protocols as independent evidence.

The entire E007 summary reproduced exactly. Paired values are frequencies
of correct predictions over training selections. Mode is the most frequent
prediction. Confusion rows give expected counts for two and full depth on
the new ten-class inputs. Prior controls remain in E007.

## Anatomical review before scoring

All 64 stayed in the denominator. Effective [mask area](../../results/E008/masks.csv)
ranged from 34.5 to 52.9% of each crop. All sampled background corners
became empty. Removing those particular pixels does not eliminate lighting,
preparation, orientation or specimen series cues. Most black backgrounds
were already close to the primary fill.

I inspected paired originals and teal diagnostic overlays for all cases,
then examined selected details at native resolution. [Inspection notes](inspection.csv)
are examples from one AI reviewer. They flag eight cases with arch concerns,
including an entire missing arch on 7-01, disconnected attachments on 7-06
and 3-12p, and further thinning of an already damaged arch on bat 3-03p.
Bat 7-17 retained fine teeth and a thin arch. On 7-24 part of a dark cavity
became transparent. Black background remained inside one orbital window on
3-07p, whereas 5-02 lost the grid through its arches. A tie can produce
a false slit (7-18, 7-20). Teeth generally looked intact, without exhaustive
tooth tracing or independent ground truth. These observations cannot assign
the performance loss specifically to missing anatomy. No repairs or exclusions.

## Exploratory follow-up

With full training, silhouette alone fixed 12 original errors and introduced
10. After seeing this, I tried one combination, concatenating independently
unit-normalized original and silhouette features with equal weights, then
using the same cosine prototype classifier. No weight search.

[Combined results](../../results/E008/fusion.csv) · [Individual results](../../results/E008/fusion_pairs.csv)

At two examples per species it reached 65.2% versus 59.1%. Most of the gain
came from RMNH targets (52.5% → 64.3%, versus 65.6% → 66.1% on ZMA).
Stone marten improved to 67.8% but whiskered bat fell from 42.4% to 16.7%.
At full depth it reached 67.5%, gaining seven correct predictions and losing
three. The choice followed inspection of E007 results. Keep it exploratory
until replicated on other specimens. No independent phone or unknown-species
test. Neither adoption of a specific segmentation model nor general rejection
of background removal follows from this pilot.

## Model selection and local feasibility

The [model scan and pilot](models.md) preceded the locked comparison. Six
other cached specimens were used for mask choice. Separate local reviews
and scores. The approved E007 inputs and caches were read only. The 64 masks
took 58.6 seconds of summed inference and preprocessing time, excluding startup
and file writes, at 414 MiB process high-water mark. About 462 MiB total local
work including pilot models and private review assets. No added packages,
specimens, cloud use or website work.

## Replay

From the repository root with the E006 ONNX environment, E007 cache and
verified U²-NetP file already present. The commands never fetch data.

```sh
export PYTHONPATH=src OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
E=experiments/E008-background
P=.local/e006/bin/python
$P "$E/segment.py"
$P "$E/encode8.py"
$P "$E/score8.py"
$P "$E/fusion.py"
.venv/bin/python "$E/browse.py"
```

Open runs/E008/review.html locally. Teal visualizations and summary sheets are
outputs only. Missing files, mask size mismatches, panel drift and encoder or
mask checksum mismatch should stop replay. Recreate vectors after changes
to transforms. The public tables contain local group keys and no media.
