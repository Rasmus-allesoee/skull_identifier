# E015 · How much do more finds per species help?

**A lot, and the gain has not stopped.** With about four times as many finds and a small trained layer, the
identifier names 79% of species and 92% of families on 164 finds nobody had seen. The E014 model
gets 72 and 88% on the same skulls. Each doubling of finds still adds two to three points. A class
for "another mammal" catches about half of the strangers, which is better than before but not good enough to
adopt. Foxes got worse, and so did the owner's cut-out skulls.

[Protocol and amendment](protocol.md) · [Review](review.csv) · [Frozen setting](frozen.json)
· [Confirmation](../../results/E015/confirmation.csv) · [Depth](../../results/E015/depth.csv)
· [Layers](../../results/E015/layers.csv) · [Refusal](../../results/E015/refusal.csv)
· [Own skulls](../../results/E015/own.csv) · [Dataset card](../../datasets/deep-finds.md)

## What exists

15,241 iNaturalist records marked as bone and 18,706 unmarked records of six scarce species were
searched. One AI judged 2,320 crops by eye and kept 1,299.

| Reference finds | Species |
| --- | --- |
| 60 or more | red fox 184, dog 95, grey squirrel 95, cat 94, rabbit 90, badger 78, muskrat 77, wild boar 77, brown rat 63 |
| 30 to 59 | sheep 54, roe deer 37, hare 37, mink 33, beaver 32, red deer 32, raccoon dog 32 |
| 10 to 29 | stone marten 25, harbour seal 19, red squirrel 16, grey seal 14, pine marten 14, hedgehog 13, otter 12 |
| Fewer | mole 5, polecat 4, weasel 4, stoat 1, bats 0 |

Sixteen species reached the target of 30, against one in E014. iNaturalist is nearly empty for the
last two rows. Only ten of the 18,706 unmarked records gave a usable palate.

## The confirmation

Sets locked at dffacbe, setting frozen at d4862ba, scored once. Uploads after 1 May 2024 by 159
observers who never lent a reference. Means over 13 species with five or more finds.

| | Species | Family | All skulls |
| --- | ---: | ---: | ---: |
| E014 model as shipped | 72% | 88% | 114 of 164 |
| E014 recipe, new references | 76% | 92% | 123 of 164 |
| **Frozen, with the trained layer** | **79%** | **92%** | **128 of 164** |

The 95% interval for species recall is 74 to 85%. Against the E014 model 20 skulls are won and 6 lost,
p = 0.009. The right species is among the first two for 145 of 164. Clear photographs give 49 of 60, hard ones
79 of 104.

| Species | E014 | E015 | Family | Species | E014 | E015 | Family |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Beaver | 12/12 | 12 | 12 | Badger | 10/12 | 10 | 10 |
| Cat | 11/12 | 12 | 12 | Rabbit | 10/12 | 10 | 12 |
| Wild boar | 11/12 | 12 | 12 | Sheep | 5/12 | 8 | 8 |
| Muskrat | 11/12 | 11 | 11 | Hare | 3/6 | 4 | 6 |
| Grey squirrel | 5/12 | 11 | 11 | **Red fox** | **6/12** | **5** | 11 |
| Dog | 10/12 | 10 | 11 | **Mink** | **4/10** | **4** | 9 |
| Roe deer | 10/12 | 10 | 11 | | | | |

Too few to judge are red deer 2/2, harbour seal 1/1, raccoon dog 2/3, brown rat 2/3, grey seal 1/2, pine
marten 1/2, and hedgehog, otter and stone marten 0/1 each. No bat, stoat, polecat, weasel, mole or
red squirrel was left to test, so nothing is known about them here.

- **False alarms.** Dog is the most common wrong name with 7, then raccoon dog 4, and red deer and stone marten 3 each.
- **Stated shares stay honest.** Answers given 50 to 70% were right 57% of the time, 70 to 90% were right
  95%, and all 50 answers above 90% were right.

## Where does the gain stop?

Development skulls, tested finder left out, averages only, every species cut to the same number of finds,
three draws.

| Finds per species | 1 | 2 | 4 | 8 | 15 | 30 | 60 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 13 species with at least 33 | 40% | 50% | 59% | 67% | 70% | 73% | |
| 8 species with at least 66 | 47% | 56% | 65% | 70% | 72% | 75% | **77%** |
| Families, the same 8 | 67% | 74% | 82% | 86% | 88% | 89% | 90% |

Not before sixty. The first eight finds matter most. After that the number has to double for
another two or three points.

## The trained layer

Softmax regression on the style-free vectors, pulled back towards the species averages. 1,237 development
finds.

| | Species | Family | 30 or more finds | 5 to 29 finds |
| --- | ---: | ---: | ---: | ---: |
| Averages | 71.5% | 90.2% | 73.9% | 66.6% |
| **Layer, strength 0.0003** | **73.2%** | **90.6%** | **77.6%** | 64.3% |
| Layer without style suppression, best strength | 70.1% | 88.3% | 74.5% | 61.2% |

It passes the rule of one point without losing families. Every fold chose the same strength
without its own finders. The interval of the gain, -0.8 to 4.4 points, includes zero in development, but the unseen skulls
agree. **It pays only where there are many finds.**

## The old species

They did not recover. On the skulls E014 used for development

| Finds, tested finder left out | E013 list of ten | E014 | E015 averages | E015 |
| --- | ---: | ---: | ---: | ---: |
| Red fox | 82/84 | 60 | 39 | 47 |
| Stone marten | 17/24 | 12 | 11 | 11 |
| Pine marten | 8/14 | 8 | 10 | 8 |
| Red squirrel | 15/16 | 12 | 12 | 8 |

Raccoon dog went from 8 finds to 32 and dog from 8 to 95, and both now attract foxes. All 24 missed foxes
looked at again were real foxes, often without cheekbones or teeth. 168 of 184 still get the right family.

## Another mammal

Forty species off the list became extra averages whose shares are added together.

| At most one in ten listed finds turned away | Known strangers caught | Unknown strangers caught |
| --- | ---: | ---: |
| Development, low similarity as in E014 | 19% | 18% |
| Development, another mammal | 46% | 33% |
| Unseen, low similarity in the frozen setting | 24% | 27% |
| **Unseen, another mammal** | **45%** | **52%** |

Species count equally. On the unseen skulls it turned away 22 of 164 listed finds and caught 72 of 145 strangers. The rule asked for half of
the unknown ones in development, so it is not adopted, and the unseen result may not change
that. It is still about twice as good as the current threshold at the same cost. It is
the one to beat, tested on fresh strangers. The model still names about seven in ten.

## The owner's skulls

| 13 listed skulls, cut out on black | E014 | E015 |
| --- | ---: | ---: |
| Photograph alone | 8 | **6** |
| With the measured length | 12 | **10** |

This is worse, and the new references cause it rather than the layer. With another plain background each
model moves by up to three skulls, so the sample cannot rank them. The gain is shown for finder
photographs and not for careful cut-outs. The harbour porpoise and all six birds are refused.

Length still helps small mustelids in museums. Exact length names 44 of 48 instead of 40, a rough guess 42.

## Limits

- Ten unseen finds were the aim. Eleven species have twelve, mink ten, hare six, and nine others one to three.
- Cat, dog, mink, muskrat, seals and grey squirrel come mostly from North America or Australia.
- The view model chose what was reviewed, so skulls unlike E014's palates are underrepresented.
- One AI reviewed views and labels. Finder labels are often made from the same photographs.
- Development scores count twice, for choosing and for reporting. Only the confirmation is clean, and it is now spent.

## Replay

```sh
export PYTHONPATH=src
E=experiments/E015-depth
P=.local/e006/bin/python
for s in deep-references-v1 outside-references-v1 deep-confirmation-v1 outside-confirmation-v1; do
  $P -m skullbench.features bioclip2 $s 4 rgb && $P -m skullbench.features bioclip2 $s 4 ends
done  # about two hours
$P $E/mix15.py folds 0/1 && $P $E/mix15.py score --write
for d in 1 2 4 8 15 30 60; do for k in 0 1 2; do $P $E/depth15.py run $d $k; done; done
$P $E/depth15.py table --write
PYTHONPATH=src:experiments/E014-thirty $P $E/choose15.py length --write
$P $E/choose15.py layers --write && $P $E/choose15.py strangers --write
$P $E/confirm15.py && $P $E/read15.py && $P $E/build15.py
```

confirm15 runs only while its table is missing, and needs the model that build14 writes as
runs/models/north-30-E014.npz. leads15, views15,
scan15, select15, review15 and freeze15 rebuild the sets from cached metadata and photographs.
