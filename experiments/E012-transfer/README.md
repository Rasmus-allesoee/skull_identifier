# E012 · What closes the gap outside Naturalis?

**A biology-trained encoder with photographic style suppressed. On 49 skulls no
encoder had seen, the frozen change got 23 of 29 finder foxes against 4, and won 35
skulls while losing 1.** No squirrel became a fox. It still cannot separate slender
from plantain squirrels, so it is the new challenger and not yet the reference.

> **Correction from [E013](../E013-size-finders/README.md).** The finds here were nearly all foxes,
> so this test could not count false alarms. With martens in the test and Naturalis references, the
> skull-on-black input called 7 of 64 other skulls foxes, and the RGB input praised below called 18.
> Read the fox gain as part recognition, part bias.

[Protocol and amendments](protocol.md) · [All settings](../../results/E012/settings.csv)
· [Species](../../results/E012/species.csv) · [Confirmation](../../results/E012/confirmation.csv)
· [Ingredients](../../results/E012/exploratory.csv) · [Depth](../../results/E012/depth.csv)

## The single confirmation

BioCLIP 2, style suppression, skull-on-black, references from other sources, frozen at
53b7f2e. Reference is DINOv2-S on the RGB crop. Skulls were chosen, cropped and locked at
b501c80, before any new encoder was scored.

| Unseen skulls | n | Reference | Frozen change | 95% range |
| --- | ---: | ---: | ---: | ---: |
| **Finder foxes** | 29 | **4** | **23** | 62–90% |
| Uploaded after BioCLIP 2's training snapshot | 15 | 0 | 11 | 48–89% |
| Clear photographs | 16 | 4 | 16 | |
| Broken, oblique or dirty | 13 | 0 | 7 | |
| Plantain squirrels | 20 | 3 | 18 | 70–97% |
| Squirrels called a fox | 20 | 0 | 0 | |

All preset criteria hold: paired exact p < 0.001, neither species worse, foxes improve on
photographs BioCLIP 2 cannot have trained on. One missed fox has an almost empty mask.

**The squirrel gain proves little.** On the development panel the same setting named all six
slender squirrels plantain too, and the reserve held plantain squirrels only.

## Development panel, 51 skulls

Museums is the mean of four species (29 skulls), finders is red fox (17). False fox counts
other species called fox with the source left out, then with it left in.

| Setting | Museums | Finders | Inside Naturalis | False fox |
| --- | ---: | ---: | ---: | ---: |
| DINOv2-S RGB, reference | 45% | 8/17 | 83% | 0 / 0 |
| DINOv2-B RGB | 36% | 7/17 | 79% | 1 / 1 |
| DINOv2-L RGB | 50% | 16/17 | 73% | 1 / 1 |
| BioCLIP 2 RGB | 35% | 10/17 | 83% | 0 / 0 |
| BioCLIP 2 black | 52% | 11/17 | 82% | 0 / 0 |
| DINOv2-S RGB + other sources | 60% | 12/17 | 83% | 0 / **5** |
| BioCLIP 2 RGB + other sources | 50% | 17/17 | 83% | 0 / 0 |
| DINOv2-S RGB, suppressed | 57% | 9/17 | 83% | 0 / 0 |
| BioCLIP 2 RGB, suppressed | 59% | 16/17 | 91% | 0 / 0 |
| **BioCLIP 2 black, suppressed + other sources (frozen)** | **75%** | **14/17** | **87%** | **0 / 1** |

Species, as correct of all:

| Label | n | Reference | BioCLIP 2 RGB suppressed | Frozen |
| --- | ---: | ---: | ---: | ---: |
| Red fox, museums | 10 | 2 | 10 | 10 |
| Red fox, finders | 17 | 8 | 16 | 14 |
| Plantain squirrel | 11 | 3 | 4 | 11 |
| Slender squirrel | 6 | 2 | 0 | 0 |
| Red squirrel, museums and finder | 3 | 2 | 3 | 3 |
| Stone marten | 2 | 2 | 2 | 0 |
| Pine marten | 1 | 0 | 0 | 0 |
| Least weasel | 1 | 1 | 1 | 1 |
| **Correct family** | **51** | **32** | **50** | **48** |

No setting passed all guards. Every BioCLIP 2 setting lost both slender squirrels the
reference had right. Amendment 2 records why the top-ranked one was still tested.

## What each lever did

- **Encoder.** Size alone did not help. DINOv2-B was worse than S, and L gained foxes
  while losing 10 points inside Naturalis. BioCLIP 2 is the only one where species outweighs
  source: a species seen in two sources is more alike (cosine 0.86) than two species from one
  source (0.83). In DINOv2-S it is the reverse, 0.64 against 0.71.
- **References from other styles.** They help foxes, but open palates in a second style exist
  only for foxes and Smithsonian squirrels. With DINOv2-S this taught "outdoor photograph
  means fox": all five other finder skulls became foxes once finder references stayed in.
  Leaving the source out had shown no problem. BioCLIP 2 RGB resisted this.
- **Style suppression, added in amendment 1.** Each Naturalis skull is rendered on four new
  grounds in new light, and directions that change without the species changing are scaled
  down. It uses no outside skull. With BioCLIP 2 RGB it raised Naturalis recall from 83% to 91%.
  Averaging the renderings without suppression was worse than doing nothing for DINOv2-S.
- **Skull-on-black.** Helped BioCLIP 2 in museums, cost some finder foxes and depends on the mask.

After the confirmation we scored the other settings on the same skulls. **Exploratory.**

| Naturalis references only | Foxes | Plantain squirrels |
| --- | ---: | ---: |
| DINOv2-S RGB | 4/29 | 3/20 |
| BioCLIP 2 RGB | 17/29 | 2/20 |
| BioCLIP 2 RGB, suppressed | **27/29** | 6/20 |
| BioCLIP 2 black, suppressed | 22/29 | 19/20 |

The simplest strong recipe is BioCLIP 2 on the RGB crop with suppression and no outside
references. It beats the frozen setting on foxes and stone martens, not on squirrels.

## Why squirrels resist

- With style held constant, plantain and slender squirrels separate at 82–94% inside
  Naturalis but only 47–70% inside the Smithsonian (chance is 50%, 17 skulls).
- Sharpness of the skull pixels alone separates them at 82% inside Naturalis, so part of our
  Naturalis score is photography.
- **Skull length does it.** From the scale bars, six slender skulls measure 34–39 mm. Ten of 11
  development and all 20 new plantain skulls measure 44–56 mm. A 42 mm cut sorts 36 of 37. The
  exception, 11-04, measures 35 mm and needs an expert. Cropping hides size from every encoder.

## Limits

- Two species in two styles were confirmed. Martens, weasels and bats outside Naturalis are
  still almost untested. Finder names are community identifications.
- Frozen BioCLIP 2 needs a 1.2 GB file, too large for a phone. Its weights are MIT. Its training
  images carry mixed licences including noncommercial. Check before any commercial use.
- The public training catalogue lists 2 of our 49 museum skulls by GBIF record, both
  development foxes. Finder foxes before the snapshot were not checked one by one.
- One AI review of views and crops. All 100 skulls outside Naturalis are now development data.
- DINOv3 was left out because its licence needs the owner's acceptance. BioCLIP 2.5 was left
  out for size and undocumented extra training images.

## Replay

Weights go in runs/weights. Pins are in src/skullid/encoders.py.

```sh
export PYTHONPATH=src
E=experiments/E012-transfer
P=.local/e006/bin/python
$P -m skullbench.features bioclip2 naturalis-palatal-images-v1  # each encoder and set
$P -m skullbench.style bioclip2                          # 25 min, DINOv2-S about 5
$P $E/score12.py && $P $E/depth12.py                     # 90 s and 25 s
$P $E/explore12.py                                       # confirm12.py refuses a second run
$P $E/constant12.py --write && $P $E/cues12.py --write && $P $E/size12.py --write
```

Encoding took about 80 minutes against the 45 planned, because the BioCLIP 2 renderings
came with amendment 1. Running several encoders at once pushed the Mac into swap.
