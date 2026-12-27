# E018 · Can the identifier learn scarce species that hardly anyone photographs outdoors?

**Partly. The new pair of models names 86% of species on skulls from 21 museums, websites and shops that never taught, against 77% for E017, and is no better on finds, 82 against 83%.** Scarce species rise from 93 to 107 of 144
photographs, mostly stoats, which go from 0 to 13 of 24. The answer hardly depends on the background any more, 243 of 304 finds are right on another finder's ground where E017
gets 169. It refuses fewer strangers, 250 against 278 of 385. It is now the default model, by a rule written before the owner's skulls were named.

[Protocol](protocol.md) · [Frozen setting](frozen.json) · [Confirmation](../../results/E018/confirmation.csv) · [Summary](../../results/E018/summary.csv) · [Scarce species](../../results/E018/scarce.csv)
· [Species](../../results/E018/species.csv) · [Two photographs](../../results/E018/joint.csv) · [Strangers](../../results/E018/strangers.csv) · [Ground test](../../results/E018/grounds-pair.csv)
· [Outline models](../../results/E018/outlines.csv) · [Own skulls](../../results/E018/own.csv) · [Dataset card](../../datasets/scarce-skulls.md)

## The search

Nature portals in Denmark, Norway, Sweden, Germany and Russia, GBIF, Wikimedia Commons, museums and shops were searched. 177,000 small pictures were sorted and about 2,300 looked like skulls. A person judged 3,573 of
them, and 1,464 passed. 408 may teach, 671 show listed species and 385 show strangers, and those are the locked test. Later 436 more museum photographs joined the teachers, 258 of
them stoats from Vancouver on the green cloth of its mink.

**Finds of the scarce species hardly exist.** All portals together gave five usable photographs of stoat, two of weasel and four of polecat. Artportalen has 37,620 mammal records with a picture and 43 mention a skull.

## Why museum skulls do not teach finds

Fox, badger and stone marten have plenty of both. With their finds taken away from the teachers, 339 finds show what museum skulls alone are worth.

| Taught by museum skulls alone, and then | Named, of 339 |
| --- | ---: |
| nothing else, tuned | 4 |
| pasted into finds' photographs | 72 |
| and finds pasted the same way | 75 |
| and every photograph competes only with its own kind | 155 |
| and new grounds all the time, and a second look at the skull alone | 186 |
| and no colour | 197 |
| *with their finds* | *280* |

- **Rare species lost by competition, the largest single step.** A finder's mink taught the model that whatever looks like a find is no stoat, because finds of stoat hardly exist.
- **The background misled it as well.** E017 drops from 264 to 180 of 319 when a find is laid on another finder's ground, and still names 50 with the skull taken out.
- **Colour gives the source away and explains little.** Naturalis photographed under yellow light, which tells 93% of pairs apart. Without colour 11 more of the 339 are right, and 20 were asked for.
- **What is left needs finds.** Museum skulls teach a species that stands apart, 99 of 122 badgers. They fail beside a relative that finders do photograph. Foxes become raccoon dogs and dogs, and no stone marten is named.

Pasting failed its own rule in all three tuned runs that used it. The other ideas that failed are in the protocol.

## The model

1. BiRefNet dynamic cuts the skull out. It was compared with six other setups on 88 exact and 96 judged outlines.
2. Two encoders look at the photograph and at the skull alone on grey, each time whole and at both ends. One sees colour, the other does not. Both are BioCLIP 2.5 with its last 12 blocks
   trained for 6,000 steps, while the ground behind most skulls changed every time.
3. Both answer together. The colour model has no say about the twelve names with fewer than 60 finds, since colour is what misled it there.

| 2,135 finds in development | Mean | Right | Scarce, of 44 | Another finder's ground, of 304 |
| --- | ---: | ---: | ---: | ---: |
| E017, on 2,133 of them | 80.9% | 1,821 | 7 | 169 |
| Colour | 83.2% | 1,840 | 13 | 239 |
| Grey | 81.5% | 1,815 | 17 | 239 |
| **Pair** | **83.5%** | **1,851** | **17** | **243** |

## The confirmation

Sets locked on 24 December, setting frozen at 4eb74b1, scored once. Mean over species with five or more photographs in a view.

| | Below | Above | Side | Mean | Family | Right |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **New collections** | | | | | | of 396 |
| E017 as shipped | 69.0% | 86.5% | 76.2% | 77.3% | 98.3% | 302 |
| **Pair** | **90.5%** | 85.7% | **81.0%** | **85.7%** | 98.3% | **332** |
| **New finds** | | | | | | of 275 |
| E017 as shipped | 78.2% | 90.6% | 80.7% | 83.2% | 97.6% | 218 |
| **Pair** | 85.7% | 85.9% | 74.2% | 81.9% | 95.3% | 215 |

- **Collections.** 47 won and 17 lost, p = 0.0002. The gain of 8.4 points has a 95% interval of 4.5 to 12.6.
- **Finds.** 19 won and 22 lost, p = 0.76. The difference lies between -7.9 and +5.2 points, so this test cannot see a gain of the size that development showed, 1.4 points.
- **The colour half alone** gets 216 finds and 329 collection skulls, the grey half 207 and 327. The pair was chosen before and stays.
- **Shares can be trusted.** One above 90% was right 210 of 212 times, and 141 of 148 for E017. Five of 385 strangers got one, two with E017.

## Every species

Right of all locked photographs, with E017 in brackets.

| Species | Finds | New collections |
| --- | ---: | ---: |
| Moose | 13 of 16 (14) | 3 of 3 (1) |
| Cattle |  | 9 of 9 (8) |
| Dog | 3 of 4 (3) | 1 of 2 (1) |
| Roe deer | 49 of 57 (52) | 7 of 9 (6) |
| Eurasian beaver | 7 of 7 (6) | 5 of 5 (4) |
| Red deer | 2 of 3 (1) | 3 of 3 (3) |
| Horse |  | 7 of 7 (7) |
| Hedgehog | 5 of 5 (5) | 13 of 14 (14) |
| Cat | 4 of 4 (4) | 18 of 19 (18) |
| Grey seal | 1 of 2 (2) | 2 of 2 (1) |
| Brown hare | 8 of 15 (11) | 11 of 12 (9) |
| Otter | 8 of 12 (10) | 14 of 17 (8) |
| Stone marten | 10 of 13 (7) | 2 of 7 (2) |
| Pine marten | 2 of 7 (0) | 11 of 12 (11) |
| Badger | 24 of 30 (25) | 16 of 18 (14) |
| Stoat | 3 of 5 (0) | 10 of 19 (0) |
| Least weasel | 1 of 2 (1) | 3 of 7 (6) |
| Polecat | 3 of 4 (2) | 11 of 18 (11) |
| Whiskered bat |  | 3 of 3 (3) |
| American mink | 4 of 6 (3) | 26 of 35 (28) |
| Raccoon dog | 7 of 7 (7) | 12 of 20 (9) |
| Muskrat | 8 of 8 (8) | 12 of 12 (12) |
| Rabbit | 2 of 4 (3) | 7 of 10 (7) |
| Sheep |  | 16 of 17 (17) |
| Harbour seal | 2 of 6 (2) | 1 of 1 (1) |
| Common pipistrelle |  | 2 of 3 (1) |
| Brown long-eared bat |  | 4 of 6 (1) |
| Brown rat | 3 of 4 (3) | 20 of 20 (20) |
| Grey squirrel |  | 5 of 8 (2) |
| Red squirrel | 1 of 2 (2) | 12 of 12 (12) |
| Wild boar | 21 of 21 (21) | 20 of 20 (20) |
| Mole | 0 of 2 (2) | 23 of 23 (22) |
| Red fox | 24 of 29 (24) | 23 of 23 (23) |

Stoats are the clear gain. Weasels lose, 4 instead of 7 of 9, because E017 called nearly every stoat a weasel. Raccoon dogs are still often called foxes, 8 of 27.
Roe deer called red deer, 9 of 66, and hares called rabbits, 8 of 27, looked like a lost sense of size. In the 2,133 development finds names of another size are as rare as with E017, 156 against 158, so that was chance.

## Two photographs of one skull

| Pairs | Pairs | One photograph | Two together | E017, two together |
| --- | ---: | ---: | ---: | ---: |
| New collections | 196 | 85% | **173, 88%** | 147, 75% |
| New finds | 99 | 83% | 83, 84% | **89, 90%** |

## Another mammal

| | E017 | Pair |
| --- | ---: | ---: |
| Strangers refused | **278** of 385 | 250 |
| Listed animals turned away | 96 of 671 | **52** |

The pair is more willing to give a name. Fishers become pine martens, North American otters become minks or otters and South American foxes become foxes.

## The owner's skulls

Thirteen listed cut-outs and seven others, never used as references and never uploaded.

| Right of 13 | E017 | Pair | E017 with length | Pair with length |
| --- | ---: | ---: | ---: | ---: |
| From below | 9 | 10 | 11 | 11 |
| From above | 10 | 11 | 13 | 11 |
| From the side | 10 | 11 | 13 | 12 |
| Below and side | 13 | 12 | 13 | 13 |
| All three | 11 | 11 | 13 | 12 |

One photograph alone is right 32 of 39 times against 29. **With a length it is 34 against 37**, so the pair gains less from a ruler than E017 does here. The stone marten is called pine marten, which is the same size, where E017 called it mink and
the length could correct it. The weasel is called mink or stoat. All seven others are refused in every view.

## Machines

All on Kaggle without paying, about 23 of 30 GPU hours in this week and at most 7 in the last. The TPU was asked for on 26 December and never came. On the owner's Intel Mac the pair takes about 20 seconds for the
outline and 10 for each encoder, so about 40 per photograph where E017 takes 12. The command needs just under two minutes for two photographs with everything it has to load, E017 23 seconds. The two encoders are 1.3 GB each.

## Limits

- Collections are clean and frontal, often on black or white. A gain there says little about finds.
- The rule of the pair was found on the development finds. Ten tuned runs and many naming settings were compared there.
- Two skulls each of stoat, weasel and polecat among the finds are no measurement. The four small mustelids and martens go from 3 to 9 of 18 photographs.
- One AI judged views, labels and outlines. Names on portals are community names.
- All locked sets are spent.

## Replay

The jobs and their settings are in [kaggle/jobs.json](kaggle/jobs.json) and run with `python -m skullbench.cloud run experiments/E018-scarce/kaggle JOB`. The long runs are free-a, grey, colour-final and grey-final, the ground tests ground-a and ground-fair, the encoders export-colour and export-grey.

```sh
export PYTHONPATH=src
E=experiments/E018-scarce
P=.local/museum/bin/python
.local/torch/bin/python $E/freeze18.py plain runs/E018/free-a runs/E018/colour  # the naming step without pasted pictures
$P $E/judge18.py runs/E018/ground-a/ways-free-a.npz runs/E018/colour runs/E018/grey/grey
$P $E/freeze18.py write runs/E018/colour runs/E018/grey/grey runs/E018/colour-final/final runs/E018/grey-final/final
$P $E/confirm18.py && $P $E/tell18.py --write  # once, with frozen.json committed
$P $E/ship18.py pack && .local/torch/bin/python $E/ship18.py own
```
