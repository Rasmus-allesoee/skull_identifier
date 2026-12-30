# State · 29 December 2026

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
- **Renderings of 3D skulls stand in for missing finds.** Five scanned foxes bring back 25 of the 90 hidden foxes that the encoder got wrong, Blair's photographs 9, and no other animal pays in sum. For the pair, which knows finds of foxes, both cost a little, 229 and 226 of 283 against 233. So they teach names with few or no finds, and stay out of the naming step for the rest.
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
- **Jobs of E019** use `.local/cloud19`, `.local/push19` and `.local/wait19` and lie in experiments/E019-breadth/kaggle. At most five processor jobs run at once. Live on 30 December, 04:45: the eight hidden-* jobs, world-grey and world-free-a until about 09:00, fetched to runs/E019/hidden and runs/E019/world as they finish, sort-museums-0 to 2, and then `.local/more19` starts search-more-0 to 5 and sort-more-0 to 5, the 12,214 museum pictures that the first search did not reach. On the Mac fetch3d.py waits for the next day's share of about 300 downloads, and `.local/sketch19 N` starts shoot-sketch-N as soon as portion N is on Kaggle.
- The private Kaggle datasets hold every crop, outline, empty ground and teaching table. Keep them, storage is free.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md) ·
  [deep finds](datasets/deep-finds.md) · [three views](datasets/skull-views.md) · [tuning](datasets/tuning-photographs.md) · [outside iNaturalist](datasets/scarce-skulls.md).
- The owner approved all collected photographs for local use and for private training copies. Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/, runs/E014/own and runs/E016/own. Never use
  them as references and never upload them.
- **Reserve.** world-finds-v2 is locked and unopened, 761 finds of 200 species from 761 people who may never teach. runs/E019/upload/away/away.json names them, and the copy on Kaggle (skull-e19-away) was renewed on 29 December. The shipped pair has learned from many of them, so it is no rival there. Compare it on the development finds. **unseen-names-v1 to v3** are locked too, 188 finds of 119 species that no photograph ever taught, for the test of names that only scans and museums teach. All older sets are spent and may teach. 6,274 likely skulls from the sources reserved for the test of E018 were never judged and may teach once they are.
- iNaturalist, Observation.org, Artportalen's site, Paris, Berkeley, Chicago, London, MorphoSource and Naturalis's own server refuse automated access. Naturalis photographs come from Wikimedia
  Commons, with the project link as contact address, two at a time.
- **No Google Cloud.** Ask before using any future credit. The new Mac arrives on 5 January 2027 and is not planned for before. D017.

## Next prompt

Continue E019 on the branch exp/E019-breadth. The audit is done, see [research.md](experiments/E019-breadth/research.md) for the ranked ideas, the cheapest test of each and the result that ends it.
Make the identifier broad as well as accurate, see D020. The tool names 834 mammals with a place and 33 without.

Place, length and careful answers are done and shipped, see the [protocol](experiments/E019-breadth/protocol.md). What they lack is depth for thin names. The next steps, in this order.

1. The left-out finds have taught the naming step and the pair with 834 mammals is the default. The version before is kept as runs/models/world-pair-e18.npz.
2. A better eye is settled. DINOv3 as a third voice gains 0.7 points and close windows on teeth nothing, so neither joins. DINOv3-L is the first choice for the small fast model.
3. 12,178 skulls among 36,165 new photographs are cropped and passed the look, nearly all white-tailed deer, raccoon, opossum and mule deer. They may teach in January and still need outlines.
4. **Museum pictures of the whole world.** All 7,524 crops of the Smithsonian's type specimens were looked at, 6,882 are good skulls of 1,037 species, 846 of them new to the tool. lift.py cuts them out on a graphics card, lay.py lays them on the grounds of finds. 28,330 pictures from 100 other collections are fetched, and 15,760 of them, from 1,227 species, could show a skull. search-museums-0 to 2 cut the skulls out and stop at 04:00 with about a third done, and the last line of each log says how far it came. Let a second round on processors do the others. sort-museums-0 to 2 start by themselves. Then look at the crops as contact sheets of 660, sorted by side, as was done for the types, and lift and lay them. Maps for 1,802 new names are in runs/E019/place/grids. Arctos refused the connection twice and is left alone.
5. Blair's pictures are scored, see above. They get an arm of their own in the next training in any case. **3D skulls are on their way.** 422 free skulls from the Smithsonian, of which 185 were photographed at up to eight a species, 626 chosen from Sketchfab and 480 from four Figshare collections cover 520 species, 263 of them new to the tool. The search through the registers of research data is saturated. shoot.py photographs them with our own renderer, lay.py finds the side of every picture and lays them on the grounds of finds. The Smithsonian ones are done and passed the look, including the 21 that a time limit had dropped. All 1067 models were looked at one by one, and 13 never teach, twelve of them by `never` in the settings of lay-sketch and lay-again. All sets are laid, Blair's renderings included. [Verdicts](results/E019/scans-look.csv). D023.
6. see-scans describes 20,549 pictures with the last graphics time of the year. Then the eight hidden-* jobs and world-grey and world-free-a, which show what the longer list costs, start by themselves. Fetch them to runs/E019/hidden. `hidden.py score` applies the first rule, for scans and type skulls apart and together. The second rule is judged on the first 63 locked finds, the rule for museum pictures on all 188. Both rules stand in the [protocol](experiments/E019-breadth/protocol.md) and were written before anything was described.

The owner has accepted the licence of DINOv3, and timm/vit_large_patch16_dinov3.lvd1689m needs no form.

Never let the owner's own models teach, since they show skulls of the private test. They may serve as a further test from all angles.

Then the training of January, from 2 January 01:00. It is written, tested and rehearsed from start to end on Kaggle with a toy encoder, and its rule stands in the [protocol](experiments/E019-breadth/protocol.md). january.py made the table, 31,762 photographs of 809 names with at most 500 finds of any name outside the north, with 438 records of AnimalClue set aside for the published comparison.
First outline-january, and look at its outlined.jpg. Then learn-wide and learn-scans, about 4.5 GPU hours each, and see-january, a quarter of an hour. name-wide, name-scans, rival-grey and rival-free-a name them on processors, and thin.py scores them, for example `thin.py FOLDER one:learn-scans.grey+learn-scans.colour`. **Speed.** Weights of eight bits make an encoder six times as fast on the Mac, 0.45 seconds a picture. light-grey and then light-free-a test on processors whether that costs names, by the rule in the protocol. If they pass, a small model taught by the winner is hardly needed. The 6,274 unjudged likely skulls are mostly fox, dog and roe deer and can wait.

Freeze one setting, open world-finds-v2 once and report every species and view, old and new names apart, two photographs, strangers and my own skulls against E018 and against a general AI that names them blind, with and without place and length.
