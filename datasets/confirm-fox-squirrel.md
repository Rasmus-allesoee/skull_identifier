# Fox and squirrel confirmation set v1

**Role.** Confirmed one frozen change on 22 December 2026, see the
[E012 report](../experiments/E012-transfer/README.md). **Development data since then.**
**Source.** 20 plantain squirrels from the Smithsonian through GBIF (CC0) and 29 red foxes
from research-grade iNaturalist observations annotated as bone (CC0 or CC BY).
Credits and links are in runs/bank/confirm-fox-squirrel-v1/records.json.
**Unit.** One palatal photograph per physical record, 49 skulls, two species.
**Inclusion.** The squirrels were set aside by salted hash in E011. The foxes come from the 98
observations E011 never opened whose observers are not in its panel. 36 showed something
like a palate and seven of those were held. Decisions are in
[review.csv](../experiments/E012-transfer/review.csv), made without any model output.
**Use.** `skullbench.sets.load("confirm-fox-squirrel-v1")`.

## Known confounds

- Species and source coincide. It can confirm a change for these two species in these two
  styles and says nothing about other species.
- **All finds are foxes.** As references without other finds they turn martens into foxes (E013).
- 13 of 29 foxes are hard: broken, oblique, dirty or partly hidden.
- 15 foxes were uploaded after 1 May 2024 and cannot be in the BioCLIP 2 training images.
- The skull mask is almost empty for fox 12-40. It stays, since a user would meet the same.
