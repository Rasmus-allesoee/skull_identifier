# E017 · Does tuning BioCLIP on skulls beat a frozen encoder?

Written before any encoder scored a new photograph for species. Counts are filled in when the sets are locked.

## Questions

1. How much do far more photographs help when nobody has checked each of them?
2. Is BioCLIP 2.5 better than BioCLIP 2 on skulls, and do sharper crops help?
3. Does tuning the encoder on skulls beat the best frozen one that learned from the same photographs?
4. Do museum skulls of stoat, weasel, polecat, martens, moles and bats carry over to photographs by finders?

## Why data comes first

E016 taught with 4,569 reviewed photographs. That is little for an encoder with 300 million weights, and E015 still gained
two to three points for every doubling. iNaturalist marks about 102,000 mammal records as bone, and we had looked at a
fraction. So the photographs are gathered first, and GPU hours are spent once.

## Photographs

- **Finds.** Every record marked as bone of the 33 names, red deer's and sheep's neighbours fallow deer and goat, and up to 600
  records of any other mammal. At most six photographs a record.
- **Sorted by a model, not by eye.** A small model on frozen vectors learned from 7,284 judgements of E013 to E016 whether a
  thumbnail shows a skull from below, above or the side. It never sees a species name. Its errors are measured on finders it did not
  learn from and on a sample judged by eye.
- **Museum.** Naturalis photographed 12,487 skulls of 759 species from below and the side. Its own server asks AI agents
  to stay away in robots.txt, which nobody had checked before. Five photographs were fetched there in this experiment before the file was read,
  and none since. Wikimedia Commons holds the same CC0 photographs and allows it.
- **Labels** are community names. Records with a standing disagreement are left out.

Photographs that no person has checked may only teach. Every score comes from photographs judged by eye.

## Who is kept apart

- **Unseen confirmation.** Uploads after 1 May 2024 by finders who appear in no earlier set. Both encoders learned from the
  same archive of 1 May 2024, so neither can have met them. Up to twelve skulls per species and view, judged by eye and locked
  before anything is trained. Those finders are removed from the teaching photographs of every species.
- **E016's test once more.** E016 had already used nearly every finder of beaver, hare, otter, martens, hedgehog and seals, so fresh ones
  exist only for the common species. The 681 test photographs and 237 strangers of E016 are therefore kept out of everything that
  teaches and out of every choice in E017, and scored once at the end. Their E016 result is known, so they are reported apart
  as a repeat and not as fresh.
- **Development.** All other reviewed finds of the finders in folds 0, 1 and 2 of the ten folds used since E013, which includes the
  spent confirmations of E012 to E015. The same finders are removed from everything that teaches. One split instead of ten, because an encoder cannot be
  tuned ten times.
- **Strangers.** Genera that never teach, tuned encoder included, and new skulls of species that do.

## Locked

1,071 crops were judged by eye and 927 kept. Nobody who was looked at teaches, 798 finders in all.

| Set | Photographs | Below | Above | Side | Skulls |
| --- | ---: | ---: | ---: | ---: | ---: |
| tuning-confirmation-v1, fresh | 568 | 130 | 188 | 250 | 411 |
| tuning-strangers-v1, fresh | 359 | 88 | 111 | 160 | 291 |
| views-confirmation-v1, the test of E016 again | 681 | 128 | 248 | 305 | 515 |
| views-strangers-v1, the strangers of E016 again | 237 | 56 | 94 | 87 | 187 |

Ten or more fresh photographs exist from below for 7 species, from above for 10 and from the side for 13. 196 of the fresh strangers
belong to 35 genera that never teach.

**Two corrections before anything locked was scored.** The first museum crops held the card with the species name, so the crops were made anew and
every source now needs a sample judged by eye. And some skulls were posted by several people, one dog skull on a campus by ten. A locked or
development photograph with a teaching find of the same genus by another finder within two kilometres takes no part in any score. Development finders teach the final
model, so for the locked photographs their finds count as well. That leaves 546 of 568 fresh photographs, 349 of 359 fresh strangers, 662 of 681 and
224 of 237 from E016, and 972 of 994 listed development finds. The names are in shared.csv.

**What teaches.** 23,402 photographs by finders and 5,348 of museum skulls, 675 species. E016 had 2,800 and 335 for the same
split. (Corrected on 24 December, an earlier version said 811 species and 3,500.) A random sample of 96 photographs that only the sorting model had accepted held about 90 crania from the stated side.

**The starting line.** The E016 recipe names 74.4% of species on the 994 development photographs, 746 of them right.

**A rehearsal before the split was final** tuned the last eight blocks of BioCLIP 2 for 600 steps on reviewed photographs alone. It lifted 73.0 to
78.7% on a development set that still held 160 photographs of E016's test. That told us that tuning works and chose nothing else.

## Arms, all scored on the same development skulls

| Arm | Encoder | Teaches |
| --- | --- | --- |
| A | BioCLIP 2 frozen, the E016 recipe | reviewed photographs only |
| B | the same | everything |
| C | BioCLIP 2.5 frozen, and either encoder at 336 pixels | everything |
| D | the better encoder with its last blocks tuned | everything |

The score is the one of E016, mean species recall on finds for each view over species with at least five finds in it, then
the mean of the three views. Family, every species, foxes against dogs and raccoon dogs, small mustelids and strangers are reported beside it.

**Rules.**

- B replaces A if it gains at least one point and foxes, pooled over views, do not lose more than two points.
- BioCLIP 2.5 is twice as large and twice as slow. It replaces BioCLIP 2 only with a gain of at least one point.
- A tuned encoder must gain at least two points over the best frozen arm. Tuning starts with one short run. If that gains less than one
  point, the reason is sought before more hours are spent.
- Settings are chosen on development skulls only. At most a dozen tuned runs are compared, and the number is reported.

**Added on 24 December, before anything locked was scored.**

- 336 pixels double the cost of a photograph, so they too need a gain of at least one point.
- The confirmed encoder is trained once more with the chosen settings and the development finders among its teachers, as the naming recipe
  has always done after a freeze. Sharpness, agreement and margin come from the run that did not see them. Nothing can be tuned on that last run.
- The untrained arm of the confirmation is the best one by these rules. That is BioCLIP 2.5 at 336 pixels with reviewed photographs only, 80.0% on the 972
  development photographs. The unreviewed ones cost untrained encoders up to three points, so giving it the same teachers as the tuned one would make it weaker.

## Confirmation, once

E016 as shipped, the best frozen arm and the frozen final setting name every unseen photograph. Then two views of one skull, strangers, and
the owner's skulls as a private test, which stay on the Mac. No choice follows from it.

## Machines and budget

No money. Kaggle gives 30 GPU hours and 20 TPU hours a week, and the counter restarts on 26 December. Processor hours are free, so
downloading, sorting and cropping run there. The plan is at most 25 GPU hours in the first week. A run saves its state and
stays under nine hours. The datasets there are private and stay for later runs, since storing them is free. The new Mac arrives on
5 January and plays no part here.
