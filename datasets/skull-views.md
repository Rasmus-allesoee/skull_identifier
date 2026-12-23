# Skulls from below, above and the side v1

**Role.** `views-references-v1` and `views-museum-v1` hold references and development skulls, `views-outside-v1` teaches
another mammal. `views-confirmation-v1` and `views-strangers-v1` were scored once in E016 and are now spent. They extend
the [deep finds](deep-finds.md).
**Source.** iNaturalist records marked as bone, in the Skulls and Bones project or with a word for skull in the text,
and the other photographs of skulls already in a set. Museum photographs come from Naturalis (165 from the side), Vancouver's Beaty
museum, Tallinn through GBIF's image cache, Kansas, Oslo and one record from the BOLD barcode archive.
**Rights.** Of 3,222 finds about two thirds are CC BY-NC and a fifth all rights reserved. Naturalis is CC0, Tallinn CC BY-NC,
Vancouver not stated. The owner approved local nonprofit use. Never publish or ship the photographs.
**Unit.** One row is one photograph. `view` says below, above or side, `catalog` the finder or the museum number. At most one photograph
per skull and view, one skull per finder and species. `skullbench.sides.skull` names the animal, and all
its photographs share a fold.
**Inclusion.** Rules in the [E016 protocol](../experiments/E016-views/protocol.md), all 4,085 decisions in review.csv.
Earlier sets hold palates only and carry no view.

| Set | Photographs | Below | Above | Side | Skulls |
| --- | ---: | ---: | ---: | ---: | ---: |
| views-references-v1 | 2,058 | 170 | 803 | 1,085 | 1,561 |
| views-museum-v1 | 241 | 8 | 43 | 190 | 213 |
| views-outside-v1 | 246 | 28 | 93 | 125 | 191 |
| views-confirmation-v1 | 681 | 128 | 248 | 305 | 515 |
| views-strangers-v1 | 237 | 56 | 94 | 87 | 187 |

## Known confounds

- **View follows species.** Hare, muskrat, roe deer and beaver appear from the side about twice as often as from above, cat and harbour
  seal do not. A model that is told or guesses the view must not take that for evidence.
- **Side views of small mustelids come mostly from museums.** Weasel, stoat and polecat have 13 finds from the side and 39 museum
  photographs. From above it is 5 finds and 28 museum photographs.
- **Vancouver's stoats and weasels lie on the same green mat**, and its stoats are from western Canada. Many now treat those as another
  species, *Mustela richardsonii*. Twelve of 34 are used for that reason.
- **Naturalis from the side repeats the backdrops of its palates**, blue grid for large skulls and black for small ones.
- **Numbers written on the bone stay visible** on many museum skulls. One weasel with its name on the bone was held.
- **Obliques sit with the side they show most.** Pictures from straight in front or behind were left out, so the identifier has not been
  tested on them.
- Region follows species as before. Cat, dog, mink, muskrat, seals, grey squirrel, horse and cattle come largely from outside Europe.
- 426 of 681 unseen photographs are hard, meaning oblique, damaged, dirty, partly hidden or with the jaw attached.
- Review caught one fox-like skull posted as a cat, two rabbits posted as rats and a carnivore posted as a shrew. Labels are community names,
  often given from the same photograph.
- Drawn in hash order among likely views, not best first. The view model still decides what counts as likely.
