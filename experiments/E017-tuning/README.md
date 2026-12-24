# E017 · Does tuning BioCLIP on skulls beat a frozen encoder?

**Yes. The tuned encoder names 87% of species on 546 fresh photographs of finds, against 77% for E016.** The best untrained encoder gets 82%, so
about half of the gain comes from tuning and half from the newer encoder. From below, above and the side it gets 88, 92 and 82%, and two photographs
of one skull are right for 169 of 178 pairs. It also refuses 79% of animals off the list instead of 42%. Finds of stoat, weasel and polecat still
fail, 0 of 7, although it learned from hundreds of museum skulls of them. It is now the default model.

[Protocol](protocol.md) · [Review](review.csv) · [Shared skulls](shared.csv) · [Frozen setting](frozen.json)
· [Development](../../results/E017/development.csv) · [Confirmation](../../results/E017/confirmation.csv) · [Summary](../../results/E017/summary.csv)
· [Species](../../results/E017/species.csv) · [Two photographs](../../results/E017/joint.csv) · [Strangers](../../results/E017/strangers.csv)
· [Own skulls](../../results/E017/own.csv) · [Dataset card](../../datasets/tuning-photographs.md)

## More photographs first

iNaturalist marks 102,000 mammal records as bone and we had looked at a fraction. A small model trained on 7,284 earlier judgements
sorted 112,000 thumbnails by view, and Wikimedia Commons holds the skulls that Naturalis photographed.

| What teaches | E016, same split | E017 |
| --- | ---: | ---: |
| Photographs by finders | 2,800 | 23,402 |
| Photographs of museum skulls | 335 | 5,348 |
| Species, on and off the list | 87 | 675 |

**It does not reach every species.** Fox comes from 817 finders and boar from 1,197. Stoat comes from 2, weasel 6, polecat 7, mole 10, otter 15,
red squirrel 21, pine marten 22, hedgehog 26 and stone marten 39. Museums add 227 stoats, 114 weasels, 129 polecats, 388 moles and 271 stone
martens, but only 20 pine martens and 10 red squirrels.

## Development

972 finds of the finders in folds 0 to 2, judged by eye, who teach nothing. Mean species recall per view, then the mean of the three views.

| Encoder | Taught by | Below | Above | Side | Mean | Family | Right |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BioCLIP 2, the E016 recipe | reviewed only | 68% | 83% | 72% | 74.5% | 88% | 720 |
| the same | everything | 66% | 81% | 68% | 71.6% | 89% | 690 |
| BioCLIP 2.5 | reviewed only | 76% | 85% | 73% | 78.2% | 92% | 757 |
| the same | everything | 74% | 87% | 74% | 78.3% | 93% | 750 |
| **BioCLIP 2.5 at 336 pixels, best untrained** | reviewed only | 79% | 86% | 74% | 80.0% | 92% | 763 |
| Tuned for 0.5 h | reviewed only | 80% | 86% | 79% | 81.5% | 95% | 796 |
| **Tuned for 2 h, frozen setting** | everything | 80% | 93% | 80% | **84.5%** | 96% | **822** |
| at 336 pixels, 4.7 h | everything | 81% | 92% | 82% | 84.9% | 97% | 833 |
| scarce species drawn more often | everything | 78% | 91% | 81% | 83.3% | 96% | 804 |
| without unreviewed museum photographs | finds and reviewed | 84% | 90% | 82% | 85.3% | 97% | 822 |

- **Tuning gains 4.5 points over the best untrained encoder here**, more than the two the protocol asked for. Eight tuned runs were compared. All
  long ones land between 83 and 85%, apart from BioCLIP 2 at 336 pixels with 79.7%.
- **Photographs that nobody checked only pay with tuning.** They cost three of four untrained encoders two to three points.
- **Sharper images and leaving out the museum both gain less than a point** and stay out by the rule. The museum photographs were meant for stoat, weasel and
  polecat, and did not help finds of them.
- Nineteen settings of the naming step landed between 83.2 and 84.3%. Weights halfway between the original and the tuned encoder gave 82.6 to 84.2%.

## The mistake that cost two runs

Naturalis lays a card with the species name beside every skull, and the first museum crops kept it. Two long runs learned from 3,268 of them before
anybody looked. A new cropper finds the cranium, paints over everything else and leaves out what it is unsure of, so 5,653 of 7,378
photographs remained and 94 more were dropped by eye. Every source now needs 96 random crops judged by eye before it may teach.
The two runs took more than five GPU hours. Earlier experiments used other crops, and 192 random ones showed no card.

## The confirmation

Sets locked at ebc9abc, setting frozen at 0a7685e, scored once. The development finders joined its teachers in one last training with the frozen settings.
Mean over species with five or more photographs in a view, 33 names.

| | Below | Above | Side | Mean | Family | Right |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Fresh finders** | | | | | | of 546 |
| E016 as shipped | 77.0% | 82.8% | 70.2% | 76.6% | 84.7% | 425 |
| Best untrained, BioCLIP 2.5 | 83.8% | 86.9% | 74.6% | 81.8% | 88.0% | 440 |
| **Tuned** | **88.5%** | **91.9%** | **81.8%** | **87.4%** | **93.1%** | **481** |
| **The test of E016 again** | | | | | | of 615 |
| E016 as shipped | 73.6% | 74.5% | 64.6% | 70.9% | 83.7% | 429 |
| Best untrained, BioCLIP 2.5 | 81.9% | 86.9% | 76.0% | 81.6% | 90.3% | 497 |
| **Tuned** | **82.3%** | **91.2%** | **81.9%** | **85.1%** | **92.7%** | **519** |

- **Against E016** it wins 75 fresh photographs and loses 19, p = 5e-9. The gain of 10.8 points has a 95% interval of 7.4 to 14.3.
- **Against the best untrained encoder** it wins 55 and loses 14, a gain of 5.7 points with an interval of 2.5 to 8.9. The repeat shows a smaller one,
  0.1 to 7.0.
- The right name is among the first two for 519 of 546. Clear photographs give 197 of 210, hard ones 284 of 336.
- **High shares can be trusted for listed animals.** A share above 90% was right 367 of 368 times. Ten of 620 strangers got one as well.

## Every species

Right of all unseen photographs, fresh and repeated together, with E016 as shipped in brackets.

| Species | Below | Above | Side |
| --- | ---: | ---: | ---: |
| Red fox | 26 of 29 (23) | 26 of 31 (29) | 27 of 31 (19) |
| Dog | 22 of 27 (14) | 27 of 30 (24) | 28 of 31 (20) |
| Raccoon dog | 2 of 2 (0) | 8 of 10 (7) | 13 of 14 (9) |
| Cat | 26 of 26 (24) | 30 of 31 (30) | 27 of 28 (23) |
| Badger | 7 of 9 (7) | 24 of 30 (24) | 24 of 30 (26) |
| Otter |  | 3 of 3 (2) | 5 of 6 (0) |
| Stone marten |  | 2 of 5 (0) | 4 of 7 (3) |
| Pine marten |  | 1 of 3 (2) | 1 of 5 (1) |
| American mink | 1 of 1 (1) | 3 of 3 (3) | 6 of 8 (3) |
| Polecat |  | 0 of 1 (0) | 0 of 1 (0) |
| Least weasel | 0 of 1 (0) | 0 of 1 (0) | 0 of 1 (1) |
| Stoat |  |  | 0 of 2 (0) |
| Wild boar | 22 of 24 (21) | 28 of 29 (23) | 27 of 28 (27) |
| Roe deer | 19 of 21 (16) | 24 of 25 (19) | 26 of 29 (24) |
| Red deer |  | 14 of 15 (8) | 9 of 20 (6) |
| Moose | 18 of 23 (16) | 19 of 23 (15) | 22 of 27 (20) |
| Cattle | 22 of 26 (16) | 24 of 27 (18) | 25 of 28 (21) |
| Sheep | 3 of 4 (2) | 24 of 26 (20) | 24 of 28 (17) |
| Horse | 3 of 4 (3) | 12 of 13 (10) | 30 of 33 (30) |
| Brown hare | 1 of 3 (3) | 3 of 6 (3) | 10 of 13 (10) |
| Rabbit | 7 of 10 (8) | 18 of 20 (10) | 23 of 27 (19) |
| Grey squirrel | 3 of 5 (3) | 11 of 12 (9) | 28 of 29 (20) |
| Brown rat | 1 of 1 (1) | 11 of 11 (10) | 12 of 15 (11) |
| Muskrat | 13 of 16 (14) | 24 of 24 (20) | 30 of 32 (25) |
| Eurasian beaver | 3 of 3 (2) | 9 of 9 (9) | 16 of 16 (15) |
| Harbour seal | 1 of 1 (1) | 12 of 12 (11) | 10 of 15 (9) |
| Grey seal |  | 1 of 3 (1) | 6 of 9 (7) |
| Mole | 1 of 1 (0) | 2 of 2 (2) | 4 of 4 (3) |
| Hedgehog | 1 of 1 (0) |  | 1 of 1 (1) |

No unseen photograph shows a red squirrel or a bat. **Finds of stoat, weasel and polecat are 0 of 7**, nearly all called mink, and pine marten is 2 of 8.
Otters from the side go from 0 to 5 of 6 and red deer from 14 to 23 of 35. Badger, hare and grey seal do not gain, from 57 to 55, 16 to 14 and 8 to 7.
False alarms are most common for cattle with 22, sheep 15 and mink 12.

**Foxes** are 41 of 49 fresh photographs against 38, and 79 of 91 with the repeat against 71. Four each of the eight fresh misses are called dog and raccoon dog.
Dogs go from 58 to 77 of 88 and raccoon dogs from 16 to 23 of 26, so the gain does not come at the cost of their rivals. From above foxes fall from 29 to 26 of 31.

## Two photographs of one skull

| Unseen pairs | Pairs | One photograph | Two together | E016, two together |
| --- | ---: | ---: | ---: | ---: |
| Fresh | 178 | 88% | **169, 95%** | 159, 89% |
| The test of E016 again | 160 | 86% | **148, 92%** | 132, 82% |

Below with above is best, 79 of 81. A second photograph still removes about half of the mistakes.

## Another mammal

| | E016 | Best untrained | Tuned |
| --- | ---: | ---: | ---: |
| Fresh strangers refused | 147 of 349 | 223 | **275** |
| of genera that never taught | 80 of 216 | 129 | **172** |
| Fresh listed finds turned away | 90 of 546 | 115 | **71** |
| Strangers of E016 refused | 164 of 271 | 189 | **220** |

**Refusal works in four of five cases for the first time**, also for genera it never met, and turns away fewer listed animals. Goats remain the main gap. 24 of them are called
sheep. South American foxes become foxes and fallow deer become red deer, which are at least close relatives.

## The owner's skulls

Thirteen listed cut-outs and seven others, never used as references and never uploaded.

| Right of 13 | E016 | E017 | E016 with length | E017 with length |
| --- | ---: | ---: | ---: | ---: |
| From below | 7 | 9 | 12 | 11 |
| From above | 7 | 10 | 12 | 13 |
| From the side | 6 | 10 | 13 | 13 |
| Below and side | 12 | **13** | 13 | **13** |
| All three | 12 | 11 | 13 | 13 |

All seven others are refused in every view. Most misses are the weasel and the stone marten called mink. The model takes 23 seconds for two photographs on the Intel Mac, needs a 1.3 GB
file and about 4 GB of memory.

## Machines

All on Kaggle, without paying. The week took about 23 of 30 free GPU hours, with sorting, cropping, fitting and export on its free processors.
Tuning trains the last 12 of 32 blocks for 4,500 steps, with one classifier each for species, genus and family. One run takes two hours on two T4 cards.

## Limits

- Fresh finders exist mainly for common species. 9 species count from below, 11 from above and 16 from the side. E016's test has rarer ones, and its result with
  E016 was known, so it is no longer blind.
- Many finds are from North America and the names are community names. One AI judged views and labels.
- Development figures guided eight runs and nineteen naming settings. The confirmation did not guide anything.
- Skulls posted twice are only caught when the places match within two kilometres.
- What length adds for small mustelids was not measured again with this encoder.
- Both confirmation sets are spent.

## Replay

```sh
export PYTHONPATH=src:experiments/E017-tuning
E=experiments/E017-tuning
P=.venv/bin/python
J="$P -m skullbench.cloud run $E/kaggle"
$P $E/leads17.py fetch BAND && $P $E/leads17.py list && $P $E/taxa17.py && $P $E/views17.py  # metadata and labels
$J thumbs     # also thumbs-more, then views-all, on Kaggle
$P $E/select17.py && $J test-crops
$P $E/review17.py sheets && $P $E/review17.py table --write && $P $E/freeze17.py --write
$P $E/museum17.py list && $P $E/fetch17.py  # two at a time, about three hours
$J crops-a    # also crops-b0 to b3 and museum-0 to 3
$P $E/look17.py finds && $P $E/look17.py museum  # judge before anything learns
$P $E/bank17.py && $P $E/teach17.py && $P $E/unseen17.py && $P $E/places17.py
$J tune-c     # also frozen-all, tune-d, tune-e, tune-g, then fit-c and fit-untrained
$P $E/arms17.py --write
$P $E/confirm17.py --rehearse && $P $E/tell17.py --rehearse
$J tune-final # then fit-final and export-final
$P $E/confirm17.py && $P $E/tell17.py --write
.local/e006/bin/python $E/ship17.py pack && .local/e006/bin/python $E/ship17.py own
```

confirm17 runs only while its tables are missing and frozen.json is committed. The jobs and their settings are in
[kaggle/jobs.json](kaggle/jobs.json).
