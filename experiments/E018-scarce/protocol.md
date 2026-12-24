# E018 · Can the identifier learn scarce species that hardly anyone photographs outdoors?

Written on 24 December while the search ran, before any new photograph and any pasted picture was scored. The gap itself and the repairs that only move
vectors had been scored by then, since they need nothing but what E017 left behind. Counts are filled in when the sets are locked.

## Questions

1. Where are photographs of stoat, weasel, polecat, pine marten, red squirrel, mole, hedgehog and bats that E017 did not have?
2. Why does a museum skull teach so little about a find, and can pasting it into a finder's photograph repair that?
3. Does a model trained on all of it beat E017 on new finds, and on the scarce species in particular?

## Search

Every source is asked for its robots.txt first. A site that turns away everybody, names our kind of agent or asks that its pictures train no
model is left alone, also when a copy of its pictures lies elsewhere. Lists are counted before anything is fetched. The sorting model of E017 looks at small
versions and never sees a name, and a person judges a random sample of at least 96 crops from every source.

## The museum gap, on species where it can be measured

Fox, badger and stone marten have many finds and many museum skulls. Their finds are taken away from the teachers and only their museum
skulls stay. What finds of them lose is the gap. All spent tests count as development here, 2,133 finds of the 33 names.

Repairs are first tried on the frozen BioCLIP 2.5, where a run takes seconds, and then with at most four tuned runs.

- Moving the vectors. The shift between museum and finds, measured on other species, is removed or added.
- Moving the picture. The museum skull is cut out and put where a finder's skull lay, with that photograph's ground, light, colour, sharpness and tilt.
  Grounds are drawn at random among all species, so no ground stands for a name, and never from development or locked finders.

## Rules, written before the first pasted picture was scored

- A repair passes if it brings back at least a third of what fox, badger and stone marten lost and the other species lose less than one point.
  What was lost is counted in finds of the three species together, and each species is reported. Made explicit after a first untrained trial, whose pasted
  pictures shared a handful of grounds by mistake.
- Only then is one model trained on everything, with the spent tests of E016 and E017 among its teachers.
- Goat joins the names if sheep then loses no more than one find in twenty and the mean does not fall by a point.
- American ermine was one species with the stoat until 2021. It may teach as stoat if the scarce species gain and the mean loses less than one point.
- At most four tuned runs are compared, and the number is reported.

**Untrained result, 24 December.** Museum skulls alone name 3 of 339 finds of the three species, against 244 with their finds. Moving vectors names at most 33.
Pasting every museum skull into four finds brings back 127, 57 foxes and 70 badgers and no stone marten, and costs the other species 0.4 points. That passes, so
two tuned runs of 2,000 steps follow, one with museum skulls alone and one with the pasted pictures.

**First two tuned runs, 24 December.** The same encoder tuned with the finds of E017 names 280 of the 339. Museum skulls alone name 4, pasted ones 72, and
the other species lose 1.8 points. That is a quarter of what was lost, so pasting as first done **fails** once the encoder learns. The missed foxes are called
dog and raccoon dog, two species without a single museum or pasted picture. Only 15 species had been pasted, so the pasted look itself could be learned
as a hint about the name.

**Third tuned run, written before it was scored.** Skulls of finders of all species are cut out and pasted the same way, up to 60 per listed species and view and
four per other species, twice each. They make up 40% of what the encoder sees of a species' finds, and the naming layer does not see them. Everything else
is as in the second run, and the same rule decides. Weights halfway to the untrained encoder are scored too, as a second reading that does not decide.

**Third tuned run, 24 December.** It names 75 of the 339, against 4 without pasting and 280 with finds, and the other species lose 3.1 points. Halfway weights name
121 and cost 3.8 points. It **fails**, and a neutral pasted look was not the cure. Laying the untrained and the tuned vectors end to end gives
no more than the better of the two, and 0.6 points when all finds teach. Pasting stays out of the encoder.

**What is left to test, written before it was scored.** Of 44 spent finds of stoat, weasel, polecat, pine marten and red squirrel the encoder of E017 names 7, and
nearly every miss is the look-alike that finders photograph often. In E017 that look-alike had almost no museum skulls, 10 of mink against 397 of stoat, so
ground and light gave the name away. The new teachers hold 110 mink, 123 martens and long-tailed weasels from America and red squirrels from Tallinn.

- First without tuning, on the encoder of E017. New teachers, a second naming step that only knows one family, and both.
- Then the fourth and last tuned run, the recipe of E017 with the new teachers, and with a family step or pasted pictures only if those helped untuned.
- It passes if at least a third of the 37 missed scarce finds are named, that is 20 of the 44, and the other species lose less than one point against E017 on
  the same finds. Then one model is trained on everything and takes the locked test.
- If it fails, no model is trained, the locked sets stay locked for a later experiment and the identifier of E017 stays.

**Changed at 22:25 on 24 December, before the fourth run started.** Untuned, the new teachers and the family step name 8 to 11 of the 44, so they are no cure.
Another cause showed up. A find of a mink competes with stoat while the model learns, although finds of stoat hardly exist, so the model learns that whatever looks like a find
is no stoat. The remedy lets a photograph compete only with species that its own kind has, finds, museum photographs or pasted pictures. In the naming step alone it
lifts the untrained encoder with pasted skulls from 138 to 180 of the 339 and the second tuned run from 74 to 93. The others lose 0.6 points in the first and gain
1.2 in the second.

The fourth run therefore builds the remedy into the training and goes back to fox, badger and stone marten, because 339 finds can show what 44 cannot. It has
2,000 steps, pasted museum skulls, a fifth of a species' finds cut out and pasted as well, and the remedy in the naming step. **The first rule decides**, against museum skulls
alone at the same number of steps. At least 92 of the 276 lost finds must come back, that is 96 named, and the others may not fall below 0.838. The test on 44 scarce finds above
was not run and does not decide.

## Locked before training

New finds by people who appear in no earlier set, of every listed species where they exist, and every scarce skull that can be found from sources that
never taught. Nobody in them teaches. Museum skulls and web pictures are reported apart from finds.

Locked on 24 December at 21:06, before any model had named one of them. Photographs, with skulls in brackets:

| Species | Finds | Collections that never taught |
| --- | ---: | ---: |
| Stoat | 5 (2) | 19 (11) |
| Weasel | 2 (2) | 7 (5) |
| Polecat | 4 (2) | 18 (12) |
| Pine marten | 7 (7) | 12 (7) |
| Stone marten | 13 (6) | 7 (5) |
| Red squirrel | 2 (2) | 12 (7) |
| Mole | 2 (2) | 23 (17) |
| Hedgehog | 5 (3) | 14 (11) |
| Bats, three species | 0 | 12 (10) |
| Other names | 235 (169) | 272 (168) |
| **All** | **275 (195)** | **396 (253)** |

385 strangers of 291 skulls are locked beside them. The scarce species are pooled as one figure for finds and one for collections, because no single
species has enough skulls. That figure and the mean over all species decide what is claimed.

## Confirmation, once

E017 as shipped and the new model name every locked photograph. Every species and view, two photographs of one skull, strangers and the owner's
skulls are reported.

## Machines and budget

No money. Free Kaggle hours only, 7 GPU hours until 26 December 01:00 and 30 a week after that. Heavy work runs there, since the Mac is shared.
