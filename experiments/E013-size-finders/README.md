# E013 · Does skull length help, and which recipe survives real finds?

**Matching references matter most. The fox gain in E012 was partly a bias.** On 102 fresh skulls
the RGB recipe named 37 of 38 foxes, but also called 18 of 35 finder martens foxes. Once finder
photographs of all the likely animals serve as references, with the tested finder always left out,
it names 80% of finds correctly and the right family for 98%. That setting was chosen on these
skulls. Expect nearer 70% of species until it is confirmed. Skull length adds little on top.

[Protocol and amendment](protocol.md) · [Review](review.csv) · [Frozen recipe](frozen.json)
· [First scores](../../results/E013/species.csv) · [Mixtures](../../results/E013/mixtures.csv)
· [Stress tests](../../results/E013/stress.csv) · [Lengths](../../results/E013/lengths.csv)

## The fresh test

102 skulls seen from below, 89 from 86 finders and 13 from museums, locked at 7a721a4 before any
encoding. Nobody whose skull was scored before is included. The owner approved noncommercial and
unlicensed photographs for local use. None is published.

| Species | Finds | Museums | Main gap |
| --- | ---: | ---: | --- |
| Red fox | 38 | 0 | |
| Stone marten | 22 | 0 | Four of them have only the finder's own identification |
| Pine marten | 13 | 1 | |
| Red squirrel | 15 | 1 | |
| Least weasel | 1 | 11 | Ten share one green cutting mat in Vancouver |

Six picks were held. One "weasel" was a rabbit whose finder suspected weasel predation. One "red
squirrel" came from Shandong, outside the range. iNaturalist has no more usable martens, weasels or
red squirrels from below. Florence has 24 bat skulls, all photographed from above.

## RGB or skull-on-black

Naturalis references only, both recipes fixed by E012. Mean over the five species above.

| Recipe | Species | Family | Martens and others called fox |
| --- | ---: | ---: | ---: |
| DINOv2-S, RGB, the old reference | 29% | 54% | 9 |
| BioCLIP 2, RGB, no style suppression | 46% | 85% | 0 |
| **BioCLIP 2, RGB, suppressed** | **51%** | **71%** | **18** |
| BioCLIP 2, skull-on-black, suppressed | 41% | 81% | 7 |

RGB wins on species, 21 skulls against 7, but fails the written family condition. Neither could be
frozen. Naturalis photographed foxes with a camera and nearly everything else on a flatbed scanner,
so "taken with a camera" had come to mean fox. E012 could not see this, since its finds were all foxes.

## Added references, left in and out

RGB with E012 suppression, 102 fresh skulls. The tested skull and its observer are always out.

| References added to Naturalis | Species | Family | False foxes |
| --- | ---: | ---: | ---: |
| None | 51% | 71% | 18 |
| Smithsonian squirrels | 47% | 74% | 16 |
| Earlier finds, nearly all foxes | 37% | 40% | 44 |
| Fresh finds of four species | 66% | 86% | 5 |
| Everything except the tested source | 38% | 41% | 43 |
| **Everything** | **76%** | **93%** | **4** |

Finds of one species drag every other find toward it. Finds of all the likely species fix that.
Leaving a source out fails the written adoption rule here, because only fox finds then remain.

## The chosen recipe

Amendment 1 compared 27 settings on all 202 skulls outside Naturalis, ten folds by observer. The
winner is the RGB crop with two changes. Style is learned from real skulls of one species in
different photographs as well as from renderings, and Naturalis, museums and finds count equally.

| Test | Skulls | Species | Family |
| --- | ---: | ---: | ---: |
| **Finds, mean of four species** | **138** | **80%** | **98%** |
| Red fox | 84 | 82 | 82 |
| Stone marten | 24 | 17 | 23 |
| Pine marten | 14 | 8 | 14 |
| Red squirrel | 16 | 15 | 16 |
| Museums, plantain squirrel | 31 | 29 | 31 |
| Museums, slender squirrel | 6 | 5 | 6 |
| Museums, least weasel | 11 | 11 | 11 |
| Naturalis, left out, mean of ten species | 106 | 86% | 98% |

- **Selection flatters it.** Choosing on half of the skulls and scoring on the other half gives
  71% of species where the chosen setting gets 82%. On finds alone it is 71% against 80%. The best
  setting planned before amendment 1 gets 67% on finds.
- **A new photographic world is still hard.** Without any finds as references the four find species
  fall to 48%. Without the Smithsonian its skulls fall from 40 to 33 of 45. Without Vancouver,
  Kansas and Tallinn the museum weasels fall from 11 to 6 of 11, so the green mat helps them.
- **What remains.** 12 of 23 errors swap pine and stone marten. One other skull is called a fox.
- **Few finds are enough.** Mean recall on finds is 48% with none, 62% with one per species, 67%
  with two, 74% with four, 77% with eight and 80% with all.
- **No sign of memorized photographs.** Finds uploaded after BioCLIP 2's snapshot score 57 of 64.
- **The small encoder keeps up.** DINOv2-S, 89 MB, reaches 73% of species and 95% of families
  with the same recipe, against 82% and 99%.
- **Licences.** Using only references with a Creative Commons licence costs three skulls of 202,
  and six points on the species mean because Vancouver states no licence.
- **Price inside Naturalis.** 86% against 91% for E012's Naturalis-only version.

## Skull length

All Naturalis photographs show a ruler or 1 cm grid. Both rulers agree within 1% on the 85 skulls
where both can be read. Slender squirrels measure 35–39 mm, weasels 32–41, plantain squirrels
35–49, red squirrels 48–52, stone martens 74–85, pine martens 77–87 and foxes 105–158.

Correct species of all skulls in each set, without length, with exact (3%) and with rough (15%).

| Setting | Skulls | None | Exact | Rough | Off by half |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chosen recipe, Naturalis | 106 | 92 | 94 | 93.2 | 78 |
| Chosen recipe, museums | 52 | 46 | 48 | 46.7 | 38.5 |
| Museums, their source left out | 52 | 34 | 39 | 35.6 | 30.5 |
| Finds, simulated lengths | 140 | 123 | 125.9 | 125 | 113.9 |
| Finds without finds as references, simulated | 140 | 102 | 114.5 | 111.9 | 96.4 |

- **Squirrels.** One more correct of 37 with exact length. The rule asked for three, which only a
  perfect score could reach here. Smithsonian plantain squirrels average 49 mm against 46 in
  Naturalis, so they overlap red squirrels. E012's 42 mm cut only separates the two Asian species.
- **Martens.** None. Pine and stone martens overlap.
- **Weasels.** No gain with references from their museum, 6 to 9 of 11 without them. Vancouver's
  are 30–36 mm, 15% smaller than Dutch ones. Size needs room for regional variation.
- **Decision.** Length stays off. It helps when the photograph looks unfamiliar and hurts when it is
  wrong. The tested code waits in src/skullid/evidence.py for the first stoat or polecat.
- **Do not read size off a snapshot.** Two stone martens beside a ruler read 91 and 96 mm, above any
  in Naturalis. The skull is closer to the camera than the ruler.

## Limits

- The fresh skulls guided the choice, so they are development data now. No reserve is left.
- Only four species have finds. Bats and the Asian squirrels have none. Removing a species' outside
  references leaves 41% recall on its outside skulls, so a species without finds is still weak.
- Ten labels compete. A badger or stoat would be forced into one of them.
- Many finder labels rest on two people looking at the same photographs. One AI review of views.
- Smithsonian red squirrels 11-18 and 11-19 measure 59 and 55 mm. They are types of Spanish and
  Chinese subspecies, another sign that size varies by region.

## Replay

```sh
export PYTHONPATH=src
E=experiments/E013-size-finders
P=.local/e006/bin/python
$P -m skullbench.features bioclip2 fresh-palatal-v1      # 5 min, dinov2-s 1 min
$P $E/length13.py --write && $P $E/inputs13.py && $P $E/sources13.py && $P $E/fuse13.py
$P $E/mix13.py && $P $E/stress13.py && $P $E/joint13.py && $P $E/depth13.py
```

Each step takes about a minute. find13, museum13, select13, propose13 and freeze13 rebuild the
set from cached metadata and photographs. Chicago's image server refused automated requests, so ten
more weasels stay out.
