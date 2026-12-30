# State · 30 December 2026

**E018 is done and its pair of models is the default. E019 is running on exp/E019-breadth, and its research audit is done.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E019 audit](experiments/E019-breadth/research.md) · 81 sources and all 284 wrong answers. The right name was second or third in 231, and in 191 the two animals differ in size by a quarter or more. Broken skulls explain little.
- **A general AI ties with our pair,** 67 of 90 development finds each when it is given our 33 names. They fail on different skulls, and one of the two is right on 77. It is the rival in every later test, D021. [Answers](results/E019/rival.csv)
- **A place opens the whole list.** Told a country, a town or coordinates, the tool chooses among 834 mammals and says species, genus or family as far as it is sure. On development finds it names a species for 70% and is right for 89% of those, where the northern 33 names without a place reach 39%. D022,
  [protocol](experiments/E019-breadth/protocol.md).
- **Confirmed on people whom no model ever saw.** On world-finds-v1, 435 finds of 143 species, the first name is right for 275 with only the country and 312 at the exact place, where the version before had 218 and 239. When it speaks it is right 89 and 92% of the time. The gain came from 7,663 finds that had been left out, taught to the naming step alone.
- **Depth decides.** Names with 100 teaching finds or more are right for 76% of unseen finds with only a country, with ten to 29 for half, with one or two for hardly any.
- **Two opinions on where the skull is.** A small and a large model each draw a box, and where they differ both places are looked at. On 1,731 whole photographs of finds 1,035 are right instead of 993, chosen on half of the finders and gaining 2.4 points on the other half.
- **Renderings of 3D skulls stand in for missing finds.** With every photograph of an animal hidden, scans alone bring back 64% of the finds that the pair names today, type skulls 66%, today's museum photographs 54%, scans and museum photographs together 78%. For names with plenty of finds they cost a little, so there they stay out of the naming step.
- **1,102 more names cost nothing when the old names keep their layer.** Learned as one layer they cost the northern finds 1.9 points, and only 5 of 51 lost finds went to a new name. From a second layer beside the old one, the pair names 1,778 northern and 445 other development finds, 1,780 and 440 before, and hidden names come back as well as ever. The locked sets have not judged it yet.
- **Lengths are measured now for 972 species.** The Smithsonian's photographs of type skulls show a scale. The shipped file had small bats a quarter too long, and 205 of its 834 lengths moved by more than a tenth.
- **Real measurements keep most of the gain.** 175 lengths that people wrote beside their record lie within 12% of the typical one when measured, 17% when guessed. A ruler still gives 3.9 of the 4.7 points that made-up lengths promised.
- [E018](experiments/E018-scarce/README.md) · On 396 photographs from new collections the pair names 86% of species on average, E017 77%. On 275 new finds it is level, 215 against 218 right. D019.
- **The background hardly matters any more.** On another finder's ground 243 of 304 finds are right and 256 on their own. E017 gets 169 and 252.
- Scarce species rise from 93 to 107 of 144 photographs. Stoat 13 of 24, polecat 14 of 22, pine marten 13 of 19, weasel 4 of 9.
- **Museum skulls alone do not teach finds** of a species whose relative finders photograph often. Fox without its finds is 98 of 188, stone marten 0 of 29.
- **A measured length is the largest known gain.** Simulated on 2,135 development finds it lifts the pair from 1,851 to about 1,951 right when exact and 1,916 when rough. Real lengths were only tested on
  the owner's skulls.
- **Two photographs** of one skull are right for 88% of pairs in collections and 84% on finds. E017 has 75 and 90%.
- "Another mammal" refuses 250 of 385 strangers, E017 278, and turns away 52 of 671 listed animals, E017 96. Goat stays off the list.
- A share above 90% was right 210 of 212 times for listed animals. Five of 385 strangers got one too.
- **The owner's 13 listed skulls** are right in 32 of 39 single photographs, E017 29. With the length it is 34 against 37, since the stone marten is now called pine marten, which a ruler cannot tell apart.
- Colour, sharper pictures, a sense of size, turned looks, broken skulls and eleven changes of the naming step gave little or nothing. Numbers are in the
  [protocol](experiments/E018-scarce/protocol.md).

- **iNaturalist could not name the owner's skulls.** The owner tried it by hand on 28 December. It suggested fungi, insects and wrong mammals. No counts were kept.
- **Speed.** Since 30 December the encoders have weights of eight bits, as right as before on 1,830 finds (1,378 against 1,377) and on the owner's skulls. Loading takes 7 seconds on this Mac and the twelve looks 7. The outline is now the slow part, 16 to 28 seconds a pass and two or three passes, so a photograph still takes 45 to 100 seconds and 5.7 GB when the Mac is busy.

## Setup and data

- No spend. Kaggle has about 0.3 of 30 GPU hours and 17.6 TPU hours until 2 January 2027 01:00. About 8 GB free on the Mac.
- `python -m skullid PHOTO [PHOTO...] [--place Denmark] [--length MM] [--rough] [--box L,T,R,B]` names one skull, about two minutes for two photographs with loading. `--place photo` reads the place from a phone picture. The default is
  runs/models/world-pair.npz and the table runs/models/places.npz with bioclip25-colour-light.onnx and bioclip25-grey-light.onnx in runs/weights, 640 MB each. `ship.py eyes full` goes back to the encoders of 1.3 GB. `--model runs/models/north-33-tuned.npz` runs E017 in 23 seconds.
- Run it with .local/torch and PYTHONPATH=src, since the outline needs torch. Use .venv for make check and .local/museum for scoring stored vectors.
- src/skullid/ has the recipe, the command and the pinned encoders. src/skullbench/ has locked sets, scoring (wide.py), museum crops without
  cards (cards.py), new grounds (ground.py), sheets for judging crops (look.py), the owner's test (own.py), words for a table (tell.py) and Kaggle (cloud.py).
- `.local/cloud18 run|status|log|get|quota` controls the jobs in experiments/E018-scarce/kaggle, `.local/push18 JOB...` starts them in turn and `.local/wait18 JOB N` waits and fetches. Run heavy work there.
- **Jobs of E019** use `.local/cloud19`, `.local/push19` and `.local/wait19` and lie in experiments/E019-breadth/kaggle. At most five processor jobs run at once. **One helper does the waiting since 30 December, 19:00:** `.local/resume19`, started in the background with its output in `.local/resume19.log`. It starts what Kaggle has not had yet, fetches what is finished and can be stopped and started again at any time, on one Mac only. `.local/resume19 look` tells what is left without doing anything. It replaces more19, fetchcuts19 and museumall19, which must not run beside it. When the app was closed at 19:15, cut-full-0 and 1, whole-512 and search-more-1 and 2 were running, search-more-0 was complete, and whole-768, search-more-3 to 5 and all of sort-more had not started. cut-512, cut-lite and cut-768 are in runs/E019/cuts.
- The private Kaggle datasets hold every crop, outline, empty ground and teaching table. Keep them, storage is free.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md) ·
  [deep finds](datasets/deep-finds.md) · [three views](datasets/skull-views.md) · [tuning](datasets/tuning-photographs.md) · [outside iNaturalist](datasets/scarce-skulls.md) · [museums and scans of the world](datasets/world-teachers.md).
- The owner approved all collected photographs for local use and for private training copies. Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/, runs/E014/own and runs/E016/own. Never use
  them as references and never upload them.
- **Reserve.** world-finds-v2 is locked and unopened, 761 finds of 200 species from 761 people who may never teach. runs/E019/upload/away/away.json names them, and the copy on Kaggle (skull-e19-away) was renewed on 29 December. The shipped pair has learned from many of them, so it is no rival there. Compare it on the development finds. **unseen-names-v1 to v3** are locked too, 188 finds of 119 species that no photograph ever taught, for the test of names that only scans and museums teach. All older sets are spent and may teach. 6,274 likely skulls from the sources reserved for the test of E018 were never judged and may teach once they are.
- iNaturalist, Observation.org, Artportalen's site, Paris, Berkeley, Chicago, London, MorphoSource and Naturalis's own server refuse automated access. Naturalis photographs come from Wikimedia
  Commons, with the project link as contact address, two at a time.
- **No Google Cloud.** Ask before using any future credit. The owner has been setting up the new Mac with an M5 Pro since 30 December. Work stays on the old one until they say otherwise, and only one of the two may start jobs. Everything outside Git has to be copied by hand (runs, .local, agent_context, data, ~/.kaggle, ~/.skull), and the Python environments must be built anew there, since they are made for an Intel chip. Scratch scripts are kept in .local/scratch. D017.

## Next prompt

Continue E019 on the branch exp/E019-breadth. The audit is done, see [research.md](experiments/E019-breadth/research.md) for the ranked ideas, the cheapest test of each and the result that ends it.
Make the identifier broad as well as accurate, see D020. The tool names 834 mammals with a place and 33 without.

Place, length and careful answers are done and shipped, see the [protocol](experiments/E019-breadth/protocol.md). What they lack is depth for thin names. The next steps, in this order.

1. The left-out finds have taught the naming step and the pair with 834 mammals is the default. The version before is kept as runs/models/world-pair-e18.npz.
2. A better eye is settled. DINOv3 as a third voice gains 0.7 points and close windows on teeth nothing, so neither joins. DINOv3-L is the first choice for the small fast model.
3. 12,178 skulls among 36,165 new photographs are cropped and passed the look, nearly all white-tailed deer, raccoon, opossum and mule deer. They may teach in January and still need outlines.
4. **Museum pictures of the whole world.** The type skulls are laid, 6,882 pictures of 1,037 species. The first third of 23 other collections passed the look with 3,440 pictures of 633 species. The other two thirds are being searched. Look at them on sheets in the same way, then lift.py on the graphics cards and lay.py on processors. With the scans they reach about 1,480 names that the tool lacks. [Card](datasets/world-teachers.md)
5. **3D skulls.** 1,054 scans of 519 species are photographed, looked at and laid, Blair's renderings beside them. Blair's pictures get an arm of their own in the next training in any case. D023.
6. **New names join as a second layer**, `none@20>few@20` in thin.py. The locked finds of new names are opened once, for the models of January. A layer of the common names alone in front of both, `core20@20>none@20>few@20`, gains 31 northern finds and loses eight others, so it [failed its rule](results/E019/core.csv). January asks once more with the arm *common*. The rule is at the end of the protocol. Once the list is final, `names.py ARM.npz`, `sizes.py` and `pack.py` write names, lengths and places for all of it. That was tried for 2,300 species on 30 December. What is missing is the step in ship.py that puts the second layer into the model file.
7. **A faster outline.** `cuts.py crops` and `cuts.py whole` apply the rule. The size that holds goes into the settings of the model.
8. **From 2 January, 01:00:** outline-january and the lifting side by side, then learn-wide and learn-scans, see-january, and the naming steps. Rules and arms in the [protocol](experiments/E019-breadth/protocol.md).

The owner has accepted the licence of DINOv3, and timm/vit_large_patch16_dinov3.lvd1689m needs no form.

Never let the owner's own models teach, since they show skulls of the private test. They may serve as a further test from all angles.

Then the training of January, from 2 January 01:00. It is written, tested and rehearsed from start to end on Kaggle with a toy encoder, and its rule stands in the [protocol](experiments/E019-breadth/protocol.md). january.py made the table, 31,762 photographs of 809 names with at most 500 finds of any name outside the north, with 438 records of AnimalClue set aside for the published comparison.
First outline-january, and look at its outlined.jpg. Then learn-wide and learn-scans, about 4.5 GPU hours each, and see-january, a quarter of an hour. name-wide, name-scans, rival-grey and rival-free-a name them on processors, and thin.py scores them, for example `thin.py FOLDER one:learn-scans.grey+learn-scans.colour`. **Speed.** Weights of eight bits make an encoder six times as fast on the Mac, 0.45 seconds a picture. light-grey and then light-free-a test on processors whether that costs names, by the rule in the protocol. If they pass, a small model taught by the winner is hardly needed. The 6,274 unjudged likely skulls are mostly fox, dog and roe deer and can wait.

Freeze one setting, open world-finds-v2 once and report every species and view, old and new names apart, two photographs, strangers and my own skulls against E018 and against a general AI that names them blind, with and without place and length.
