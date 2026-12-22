# E014 · Can the identifier grow from ten to thirty species?

Written before any encoder scored a species on a new skull.

## Labels

Thirty mammals that people in northern Europe find. Eight come from earlier experiments: red fox,
stone marten, pine marten, least weasel, red squirrel and three bats. New: badger, stoat, polecat,
American mink, otter, hedgehog, mole, brown hare, rabbit, roe deer, red deer, wild boar, sheep, cat,
dog, raccoon dog, harbour seal, grey seal, grey squirrel, brown rat, muskrat and Eurasian beaver.
The two Asian squirrels leave the list and serve as species outside it.

## Photographs

- **View.** One photograph from below per physical skull, chosen by eye. A small view classifier,
  trained on the views picked by hand in E013, only decides which thumbnails are looked at first.
- **Finds.** iNaturalist, European and recent uploads first. One skull per observer and species.
- **Museums.** Up to ten Naturalis skulls per new species. Stoats and polecats from Vancouver and
  Paris, because the ten earlier Vancouver weasels all lie on one green mat.
- **Held.** Not seen from below, mostly covered, less than about half a skull, a locality outside the
  range, or an animal that contradicts its label. "Hard" marks oblique, damaged, dirty, partly hidden
  or jaw-attached skulls.
- **Outside species.** Plausible finds that are not on the list, close relatives and distant ones.

## What exists

Usable finds seen from below, after review, one per observer. Naturalis counts are photographed palates.

| Supply | Species |
| --- | --- |
| 16 or more finds | badger, mink, rabbit, roe deer, red deer, wild boar, sheep, cat, dog, raccoon dog, grey squirrel, brown rat, muskrat, beaver, red fox |
| 10 to 15 | otter, hedgehog, hare, harbour seal, grey seal |
| Fewer than 10 | mole 5, polecat 3, stoat 1 |
| None | bats, and nothing new for martens, weasel and red squirrel |

Naturalis has badger 119, stoat 71, polecat 249, otter 57, hedgehog 84, mole 736, harbour seal 79, grey squirrel 18
and mink 5. It has no usable palates of hare, rabbit, deer, sheep, cat, dog, raccoon dog, grey seal, brown rat,
muskrat or beaver, and its five wild boars come from Japan and Indonesia.

## Two halves that never mix

Every observer goes to one side only. References take up to eight finds per new species.
The confirmation takes the rest, up to eight per species, and only uploads after 1 May 2024, which
BioCLIP 2 cannot have been trained on. Anyone used in an earlier set stays on the reference side. Outside species
are divided by species, so the confirmation meets strangers that never tuned anything.
Stoat and polecat finds are too few, so ten unseen Naturalis skulls join the confirmation and are
reported apart. Skulls beyond eight per side stay unscored as a reserve.
Both halves are locked with hashes before scoring. The confirmation is encoded only after the freeze.

## Development, on the reference half with the tested observer left out

The frozen E013 recipe is the default: BioCLIP 2, RGB crop, style learned from renderings and real
photographs, worlds counted equally, shrinkage 0.6. Two things are new, since most new species have
no museum skulls at all, and they could turn into a shortcut:

1. **As frozen.** Each species averages the worlds it has.
2. **Finds only.** A species with at least five finds uses only those as its reference.
3. **Borrowed.** A missing world is estimated from the average shift of species that have both.

Each also with at most eight finds per species, because 84 foxes give a smoother average than eight
badgers. The frozen version stays unless another one gains more than two points of mean species
recall on finds without losing family. The change must be the simplest that does so.

**Strangers.** Three scores for "not on the list": the best similarity, the gap to the runner-up and
the highest species probability. Keep the one that best separates listed finds from outside species. Set its
threshold where one in ten listed finds is refused.

**Length.** Lengths from the rulers and grids of Naturalis and Vancouver. Compare no length, exact
and rough on every measured stoat, weasel, polecat, mink and marten, each left out in turn. Length
pays if exact length gains at least three skulls among stoat, weasel and polecat, and rough length
loses none.

## Confirmation, once

The chosen recipe and the E013 recipe name every confirmation skull with all references in place.
Report species, family and false alarms per label, 95% intervals, clear and hard skulls, and the
share of outside skulls that get a species name. No choice follows from it.

## Owner's skulls

Fourteen mammal skulls from the owner's own collection, seen from below, with measured lengths. Scored
once after the freeze as a private test of a careful photographer. Never a reference. The harbour
porpoise and the birds count as outside species.

## Budget

No new weights. About 45 minutes of encoding on this machine. Species with too few finds are reported as
such, rather than relaxing the view rule.
