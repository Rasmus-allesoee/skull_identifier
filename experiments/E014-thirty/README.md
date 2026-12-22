# E014 · Can the identifier grow from ten to thirty species?

**Yes, with a confirmed 67% of species and 88% of families.** That is one single test on 147 finds
from 137 finders, all uploaded after BioCLIP 2 was trained. The right species is among the first two
names for 90%. The recipe from E013 reaches 60 and 82% on the same skulls. The gain comes from
close-ups of both ends of the skull and an estimated museum style for species without museum
photographs. Skull length now pays off for small mustelids. The identifier still names almost every
mammal it does not know.

[Protocol and amendment](protocol.md) · [Review](review.csv) · [Frozen setting](frozen.json)
· [Confirmation](../../results/E014/confirmation.csv) · [Settings](../../results/E014/mixtures.csv)
· [Lengths](../../results/E014/length-gain.csv) · [Own skulls](../../results/E014/own.csv)
· [Dataset card](../../datasets/north-mammals.md)

## What exists

443 finder photographs from below were picked by eye out of 9,110 thumbnails, and 431 kept after
review. A small view classifier only decided which thumbnails came first.

| Usable finds, one per observer | Species |
| --- | --- |
| 16 or more | badger, mink, rabbit, roe deer, red deer, wild boar, sheep, cat, dog, raccoon dog, grey squirrel, brown rat, muskrat, beaver, red fox |
| 10 to 15 | otter, hedgehog, hare, harbour seal, grey seal |
| Fewer | mole 5, polecat 3, stoat 1 |

Naturalis has usable palates of only nine of the 22 new species. Review caught two "grey squirrels" from
Yucatán, five wild boars from Japan and Indonesia, and two hares with a rabbit's palate.

## The confirmation

Locked at 3cbd399 before any scoring, setting frozen at 8ca522b, scored once. Every reference stays in
place and nobody in the test ever lent a reference. Means over 17 species with five or more finds.

| | Species | Family | Among the first two |
| --- | ---: | ---: | ---: |
| E013 recipe | 60% | 82% | 121 of 147 |
| **Frozen setting** | **67%** | **88%** | **132 of 147** |

Pooled, 98 of 147 are right, 95% interval 59 to 74%. The new setting wins 12 skulls and loses 4
against E013, p = 0.08, so the size of the gain is uncertain. Clear photographs give 50 of 72, hard
ones 48 of 75.

| Species | Right | Family | Species | Right | Family |
| --- | ---: | ---: | --- | ---: | ---: |
| Beaver | 8/8 | 8 | Roe deer | 5/8 | 6 |
| Red deer | 8/8 | 8 | Rabbit | 5/8 | 8 |
| Cat | 7/8 | 7 | Sheep | 5/8 | 5 |
| Muskrat | 7/8 | 7 | Mink | 4/8 | 8 |
| Brown rat | 7/8 | 7 | Harbour seal | 3/6 | 5 |
| Dog | 6/8 | 7 | Grey squirrel | 3/8 | 6 |
| Badger | 6/8 | 8 | Hare | 2/6 | 5 |
| Wild boar | 6/8 | 6 | **Raccoon dog** | **1/8** | 8 |
| Red fox | 6/8 | 8 | | | |

Too few to judge are hedgehog 3/3, mole 2/2, grey seal 2/3, otter 2/4, stoat 0/1 and polecat 0/2. Ten
unseen Naturalis skulls gave stoat 4/5 and polecat 4/5, in a familiar style.

- **Errors are look-alikes.** Raccoon dogs become foxes or dogs, hares and rabbits swap, grey squirrels
  become red ones. False alarms spread out, with dog 6 and fox 5 as the most common wrong names.
- **The stated shares are honest so far.** Answers given 50 to 70% were right 60% of the time, 70 to 90%
  were right 92%, above 90% were right 95%. This holds for listed species only.

## Species outside the list

| Stranger | Skulls | Named anyway | Usual answer |
| --- | ---: | ---: | --- |
| Moose | 8 | 8 | Red deer, the right family |
| Muntjac | 5 | 4 | Roe deer, the right family |
| Coypu | 8 | 8 | Beaver or muskrat |
| Horse | 5 | 5 | Red deer, boar or seal |

25 of 26 get a name, while the threshold turns away 8 of 147 listed finds. **Refusal does not work for
mammals.** None of three scores separated strangers in development either, because a close relative
looks more typical than a damaged listed skull. The owner's six bird skulls were all refused.

## Skull length

Measured museum skulls, each left out of the image references and of the lengths.

| | Skulls | No length | Exact | Rough | Wrong by half |
| --- | ---: | ---: | ---: | ---: | ---: |
| Weasel | 23 | 20 | 22 | 20 | 0 |
| Stoat | 13 | 9 | 12 | 10.2 | 3 |
| Polecat | 12 | 11 | 11 | 10.9 | 6 |
| Seven other species | 68 | 62 | 61 | 61.3 | 47 |

Exact length passes the written rule, so it is an optional input. A rough guess is neutral. A length that is badly
wrong does real harm, so leave it out when unsure.

## The owner's skulls

Thirteen listed skulls from the owner's collection, nine species, cut out on black. Never used as references.

| | Species | Family |
| --- | ---: | ---: |
| Photograph alone | 8 of 13 | 10 of 13 |
| **With the measured length** | **12 of 13** | **13 of 13** |

Without length all three harbour seals are called badger. With it, one becomes a grey seal. Lengths of
species never measured here are typical values from general knowledge, written after the
owner's lengths had been seen. Moving them at random by 10% still gives 11 of 13 on average, 8 to 13 in
200 draws. On nine original photographs the automatic crop found the whole skull each time.

## How the setting was chosen

Development skulls only, tested finder left out, means over 24 species with five or more finds.

| Setting | Species | Family | Foxes and others called dog |
| --- | ---: | ---: | ---: |
| E013 recipe | 58% | 81% | 27 |
| Finds alone as references | 53% | 80% | 15 or fewer |
| Close-ups added | 60% | 82% | 26 |
| **Close-ups and borrowed museum style** | **62%** | **83%** | **18** |
| The same with less style suppression | 63% | 81% | 17 |

Dog has no museum skulls, so finder photographs leaned toward it. Estimating the missing museum
style removes a third of those. The last row fails the family condition, 80.7 against 81.1%. **A longer list also costs
the old species.** Finder foxes fall from 82 to 60 of 84 and stone martens from 17 to 12 of 24.

**More finds keep helping.** With the confirmation spent and pooled, 238 finds of 15 species give

| Finds per species | 1 | 2 | 4 | 8 | 14 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Species | 41% | 56% | 60% | 67% | **74%** |
| Family | 66% | 79% | 80% | 84% | 88% |

## Limits

- No confirmation for martens, weasel, red squirrel and bats, whose finds are used up.
- Views from below only. The command cannot tell when a photograph shows another view.
- Finder labels are often made from the same photographs, and one AI reviewed views and labels.
- Mink, seals, grey squirrel and muskrat come mostly from North America.
- The confirmation is spent and now counts as development data.

## Name one photograph

```sh
PYTHONPATH=src .local/e006/bin/python -m skullid photo.jpg --length 82
```

It finds the skull, prints the three best species and the family, and takes 10 to 20 seconds. `--box`
corrects the crop, `--rough` marks a guessed length. The model file and encoder stay local.

## Replay

```sh
export PYTHONPATH=src
E=experiments/E014-thirty
P=.local/e006/bin/python
for s in north-references-v1 strangers-tuning-v1; do $P -m skullbench.features bioclip2 $s 3 rgb; done
$P -m skullbench.style bioclip2 3 north-references-v1 rgb
# Then "ends" instead of rgb for these and the four older sets. About 35 minutes in all.
$P $E/length14.py --write && $P $E/mix14.py --write && $P $E/gain14.py --write
$P $E/build14.py && $P $E/confirm14.py && python3 $E/read14.py && $P $E/depth14.py --write
```

leads14, views14, triage14, finds14, naturalis14, museum14, extra14 and freeze14 rebuild the sets from
cached metadata and photographs.
