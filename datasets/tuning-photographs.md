# Photographs for tuning the encoder v1

**Role.** `tuning-confirmation-v1` and `tuning-strangers-v1` were scored once, on 24 December 2026 for E017, and are spent. They may join the teachers. The teaching
table of E017 adds 20,602 finds and 5,013 museum crops that no person judged one by one. They may only teach, and no
score may ever come from them.
**Source.** iNaturalist records marked as bone, 102,000 of them, and Naturalis skulls as Wikimedia Commons holds them. Reviewed photographs of
E006 to E016 join them, apart from the test of E016.
**Rights.** Finds are mostly CC BY-NC, many all rights reserved. Naturalis is CC0. The owner approved private training copies. Never publish or ship
the photographs.
**Unit.** One row is one photograph. `who` is a hash of the finder or the museum number, and nobody stands on both sides of a test.
**Inclusion.** Rules and counts in the [E017 protocol](../experiments/E017-tuning/protocol.md). A model on frozen vectors sorted the finds by view.
Museum crops come from `skullbench.cards` and leave out what its picker was unsure of.

| Checked by eye, random crops | Judged | Other thing or no skull | Cut | Skull small in the box |
| --- | ---: | ---: | ---: | ---: |
| New finds | 240 | 7 | 12 | 13 |
| New museum crops, before 94 with cards were dropped | 192 | 5 | 3 | 0 |
| Earlier museum sets | 96 | 0 | 0 | 0 |
| Earlier finds | 96 | 0 | 0 | 0 |

## Known confounds

- **Museum photographs carry the name.** Naturalis lays a card with the species name beside every skull. The first crops of E017 kept it, and two
  training runs learned from 3,268 of them. The table above is from the repaired crops. A few small tags may remain.
- **Numbers and sometimes names are written on the bone** and stay visible.
- **Backdrop follows size in Naturalis**, blue grid for large skulls and black for small ones. Flat patches show where cards were painted over.
- **Stoat, weasel, polecat, mole and bats are almost only museum skulls.** They have 0 to 14 finds each, against hundreds for fox, dog and boar.
- **Labels are community names.** Rows without research grade count less. Two of 1,071 judged test candidates showed another animal than their name.
- **Region follows species.** Many finds are North American. Skunk, coyote, woodchuck and American beaver have about 500 each and grey squirrel 382,
  while European beaver has 94, red squirrel 39 and hare 126.
- The sorting model decides what counts as a view, so odd angles are underrepresented.
