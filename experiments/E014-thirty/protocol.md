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

## Amendment 1, after the first development scores

**Seen so far.** The E013 recipe names 58% of species and 81% of families over 24 species with five or
more finds. Finds only and borrowed worlds do no better, 53% and 58%. Dog has no museum skulls and
collects 27 wrong finds, mostly foxes. None of the three refusal scores separates strangers. Most
errors stay among look-alikes, such as hare and rabbit or the two seals. The confirmation has not
been encoded.

**Pilot.** Encoders see the whole skull at 224 pixels, so teeth and sutures are lost, and finders turn
skulls every way. On DINOv2-S, averaging the photograph with a close-up of each end of the crop
raised species from 51 to 59% and family from 70 to 79%. Averaging four rotations gave 53 and 75%.

**Next.** Encode the two close-ups of every reference and development skull with BioCLIP 2, each
covering 60% of the long side. Average the three vectors, with half weight for a close-up.
Compare with the photograph alone under the same three ways to combine worlds and with shrinkage
0.6 or 0.3, since more species may need less suppression.

**Rule.** Freeze the setting with the highest species recall on finds whose family recall is no lower
than that of the E013 recipe. Within one point take the one closer to E013. The confirmation then
scores the frozen setting and the E013 recipe side by side.

**Frozen.** Close-ups, borrowed worlds, shrinkage 0.6, with 61.9% of species and 83.0% of families
against 58.4 and 81.1% for E013. The highest species score, 63.3% with shrinkage 0.3, fell below
E013 on families. No refusal score works, and the similarity threshold is kept only so the
confirmation can measure it. Exact length names 45 of 48 weasels, stoats and polecats instead of
40, a rough guess 41, so length becomes an optional input.
