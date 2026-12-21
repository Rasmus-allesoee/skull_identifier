# E010 · How much does the viewing angle matter?

**Match the view first.** For the same 19 individuals, changing from the
trained view to the other view cost 29.1 percentage points with a palate
reference and 21.5 with a side reference. Combining the two RGB views
scored 81.1%, below palate alone at 86.6%. Keep the palate as the reference
and a second view optional. Neither two-view method beat both single views
in both collection directions.

[Protocol](protocol.md) · [Coverage](../../results/E010/coverage.csv) · [Results](../../results/E010/summary.csv)
· [Per species](../../results/E010/species.csv) · [Paired predictions](../../results/E010/paired.csv)

## First comparison across collections

These are expected top-1 species recalls in percent, with one opposite-source
training individual per species. Each column gives training → query view.
Both uses paired training and paired queries. Each direction weights four
species equally, then the mean gives each direction equal weight.

| Features and target | Palate → palate | Side → side | Palate → side | Side → palate | Both |
| --- | ---: | ---: | ---: | ---: | ---: |
| RGB, RMNH (11) | 78.1 | 76.6 | 78.6 | 38.9 | 76.6 |
| RGB, ZMA (8) | 95.0 | 76.9 | 36.3 | 71.6 | 85.6 |
| **RGB mean** | **86.6** | **76.7** | **57.4** | **55.2** | **81.1** |
| RGB + silhouette, RMNH | 75.0 | 76.6 | 46.3 | 38.8 | 75.0 |
| RGB + silhouette, ZMA | 88.4 | 92.8 | 58.4 | 45.0 | 100 |
| **RGB + silhouette mean** | **81.7** | **84.7** | **52.3** | **41.9** | **87.5** |

- The palate-trained RGB model's mismatch cost came from ZMA targets.
  On RMNH it gained 0.5 points when shown a side view. Changing query
  view with a side-trained model cost 37.7 points on RMNH and 5.3 on ZMA.
- Adding the side to palate RGB cost 5.5 points on average. Adding the
  palate to side RGB gained 4.4. The silhouette challenger improved its
  own palate score by 5.8 points with both views, concentrated in ZMA.
- Two of four species have just one individual per collection. A miss
  on either changes that direction's species average by 25 points at
  full training depth. With each skull weighted equally, one-example
  RGB scores are 79.5% palate, 62.6% side and 70.3% both.
  The four labels exclude several close competitors from E009.

## Depth and errors

With all available opposite-source examples (1–5 per species), RGB palate
got 17/19, side 13/19 and both 15/19. Adding the second view to palate
lost whiskered bats 3-01p and 9-30, both called brown long-eared bats,
and recovered none. Compared with side alone it recovered 3-02p and 7-19.
The silhouette challenger got 15/19, 18/19 and 17/19 respectively. Combining
recovered 7-16 and 9-26 over palate and lost 7-17 versus side.

- **Bats.** At depth one, side RGB scored 6.3% on RMNH whiskered bats
  and 25% on ZMA. At full depth three RMNH animals became red squirrels.
  Both views with silhouettes missed all four RMNH whiskered bats and
  got all four ZMA ones right at depth one. RMNH shows detached jaws,
  ZMA shows tied or associated jaws. Jaw pose, lighting, pixel size and
  collection are entangled. Both brown long-eared bats have gaping jaws.
- **Depth two.** Only whiskered bat and red squirrel supported this
  comparison. Across these same 15 targets, one → two increased RGB
  palate from 82.8 to 87.5%, side from 67.7 to 69.7% and both from 75.9
  to 83.3%. With silhouettes, palate rose from 78.3 to 87.5%, side
  from 83.1 to 92.4% and both from 80.5 to 87.5%. This binary task
  cannot establish a benefit among close relatives.

### Separate mixed-collection diagnostic

Hold out one skull at a time, depth one, all 23 pairs and six labels.
Mean species recall was 79.5% palate, 87.8% side and 88.9% both for RGB,
and 81.4%, 80.2% and 90.1% with silhouettes. Mismatched RGB scored
38.7% in either direction. Same-collection training is possible here.
The label set and targets also change, so the gap from the main comparison
cannot be attributed solely to collection.

- **Martens.** Both stone martens are RMNH. Each most often became
  pine marten with palate training and a side query. RGB palate scored
  50%, side and both 100% on stone martens. Both pine martens were
  correct for all matched RGB arms. The stone martens have open jaws,
  the pine martens closed jaws. Preparation could distinguish these four.
- **Squirrels.** Both slender squirrels are ZMA, against a similar pale
  background. They scored 100% with matched views, but both most often
  became red squirrels with side training and a palatal query. Red squirrel
  9-41 on a grid most often became a slender squirrel under paired RGB.
  No plantain squirrel passed lateral review.

## How many pairs survived?

Rejoined all 106 palatal groups to the pinned [Naturalis archive](../../datasets/README.md).
Required one preserved specimen, the same catalogue, occurrence, binomial
and exact palatal link plus a distinct, uniquely linked lateral still.
Both media and occurrence have CC0 designations. The snapshot lacks an
identification qualifier column. Retain the prior provisional collection
labels, without independent redetermination.

| Partners | Reviewed | Visible or suspected marks | Other holds | Paired |
| --- | ---: | ---: | ---: | ---: |
| [Cached](cached.csv) | 36 | 19 | 7 | 10 |
| [Additional](add.csv) | 45 | 31 | 1 | 13 |
| Total | 81 | 50 | 8 | 23 |

Of the 50, 31 had cranial writing, 11 mandibular writing, six both and
two uncertain marks. Counts concern the side-view subject. Separate jaws
outside the crop could themselves be marked. The other eight had unsuitable
pose or visibility. Reviewed 44 RMNH and 37 ZMA partners, keeping 13 and 10
respectively. Ten retained images show associated jaws. Separate jaws may
leave peripheral tips. These targeted yields describe the reviewed subset.
25 partners remain unchecked. Losing a pair never removes its usable palate.

Reviewed source sheets, proposals and final crops, with native checks of
ambiguous regions. The lat suffix can even describe a second ventral
exposure (5-33). Reused prior physical groups and checked file hashes and
crop hashes. Inspected 253 lateral pair distances including reflections.
Closest were red squirrels 2-07p and 9-42, 27/256 bits apart. Different
catalogues, orbital wall defects and cranial details support separate
individuals despite similar preparations. One AI review cannot exclude
every alias, mark or misidentification.

## Implementation and replay

Groups and rules frozen at eec2d1f. Use E007's exact training subset
integration for each query, including the same available individuals
across treatments. The paired representation concatenates normalized
palatal and lateral features before computing class prototypes. The frozen
E008 challenger first concatenates normalized RGB and silhouette features
within each view. No new parameter fitting beyond class means. U²-NetP
filled the gape on 2-13p and dropped jaw material on 7-20. All masks count.
View labels are known for this experiment. No automatic pose detection,
field validation or calibrated probabilities.

```sh
export PYTHONPATH=src OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
E=experiments/E010-views
P=.local/e006/bin/python
$P "$E/partners.py" --plan
$P "$E/partners.py"
$P "$E/freeze10.py"
$P "$E/encode10.py"
$P "$E/score10.py"
```

Local replay uses existing E006–E009 inputs and weights. Only explicit
--fetch on partners.py allows missing selected additions. The pilot fetched
99,228,362 bytes. Generating 23 masks and 46 side embeddings took about
39 seconds on the Intel Mac. See runs/E010/pairs.jpg and shapes.jpg locally.
Review sheets, filenames, ink derivatives and truth fields never enter
the encoder. With locked local caches only score10.py is needed. It checks
source, group, model and partner identity. The paired table gives expected
hit frequencies and most common predictions across training choices.
An independent enumeration reproduced all 910 hit frequencies and verified
modal winners. E009 replay remained unchanged.
