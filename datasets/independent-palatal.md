# Independent palatal panel v1

**Role.** Development comparison outside Naturalis. Never a final test.
**Source.** Smithsonian, Berkeley, Oslo, Paris and Museums Victoria through GBIF,
and research-grade iNaturalist observations annotated as bone. CC0 or CC BY per
photograph. Credits and links are in runs/E011/panel.json. Attribute CC BY images
if any are ever shown.
**Unit.** One palatal photograph per physical record, 51 skulls, seven species.
52 were locked. 11-17 was withdrawn as a mislabelled *Histiotus velatus*.
**Inclusion.** Rules in the [E011 protocol](../experiments/E011-independent/protocol.md).
Lock in groups.sha256 there, decisions in review.csv.
**Images.** `skullbench.sets.load("independent-palatal-v1")` returns records, crops and
masks, checked against the lock beside this card.
**Held back.** Nothing. The former reserve became the [confirmation set](confirm-fox-squirrel.md).

## Known confounds

- All museum squirrels are Smithsonian type specimens in one photographic series,
  mostly from Southeast Asian islands. No bats. Museum foxes are mostly North American.
- Finder photographs are 17 foxes and five other skulls.
- Finder identifications are often made from these same photographs.
- Two skulls are 300 px copies because the museum host refused access.
- **Source predicts species.** 17 of 22 finder skulls are foxes and 11 of 25 Smithsonian
  skulls are plantain squirrels. Used as references without balancing, they turn finder
  skulls into foxes and Smithsonian squirrels into plantain squirrels (E012).
- Skull 11-04 (USNM 196670, type of *Sciurus atristriatus*) measures about 35 mm, while the
  other ten plantain squirrels measure 46 to 53 mm. Possibly young. Needs an expert.
