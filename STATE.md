# State · 2 January 2027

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
- **The bar for January.** Today's pair with the teachers of January in its naming step gets 2,253 of 2,931 development finds right with the place, 1,780 northern and 473 others, where the tool has 1,780 and 440. A new encoder has to reach 2,297. [Scores](results/E019/january.csv)
- **DINOv3 is the strongest encoder so far, by far.** Tuned on the same photographs as *learn-scans*, it names 2,419 of 2,931 development finds with the place, one look in colour, where *learn-scans* has 2,286. Without a place it is right for 91.5% of the northern finds, *learn-scans* 86.4%. It has 303 million weights instead of 632. AnimalClue's test part says the same, 777 against 684 of 1,061. Averaging weights is out.
  Whether the encoder or its higher learning rate did it is being asked.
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
- **Speed.** A photograph takes 1.4 to 1.9 seconds on the M5 Pro, 45 to 100 on the old Intel Mac. A graphics chip runs the full encoders (src/skullid/chip.py) and draws the outline at full size. A computer without one uses encoders of eight bits, as right as the full ones on 1,830 finds, and draws outlines at 512 pixels, which costs at most half a point a pass. [Table](results/E019/cuts.csv)

## Setup and data

- No spend. Kaggle had 17.1 of 30 GPU hours and all 20 TPU hours left at 11:26 on 2 January, renewed on 9 January 01:00. 559 GB free on the Mac.
- `python -m skullid PHOTO [PHOTO...] [--place Denmark] [--length MM] [--rough] [--box L,T,R,B]` names one skull, about ten seconds with loading. `--place photo` reads the place from a phone picture. The default is
  runs/models/world-pair.npz and the table runs/models/places.npz with bioclip25-colour-light.onnx and bioclip25-grey-light.onnx in runs/weights, 640 MB each. `ship.py eyes full` goes back to the encoders of 1.3 GB. `--model runs/models/north-33-tuned.npz` runs E017 in 23 seconds.
- **The work lives on the new Mac since 31 December,** an M5 Pro with 48 GB. The old one is retired. Four environments, all Python 3.12 from Homebrew: .local/torch runs the tool, the encoders and jobs of Kaggle (requirements-tool.txt), .local/museum scores stored vectors, .venv is for make check, .local/kaggle holds the Kaggle command. Their exact packages are listed in .local/packages. Scratch scripts are kept in .local/scratch.
- src/skullid/ has the recipe, the command and the pinned encoders. src/skullbench/ has locked sets, scoring (wide.py), museum crops without
  cards (cards.py), new grounds (ground.py), sheets for judging crops (look.py), the owner's test (own.py), words for a table (tell.py) and Kaggle (cloud.py).
- `.local/cloud18 run|status|log|get|quota` controls the jobs in experiments/E018-scarce/kaggle, `.local/push18 JOB...` starts them in turn and `.local/wait18 JOB N` waits and fetches. Run heavy work there.
- **Jobs of E019** lie in experiments/E019-breadth/kaggle. `.local/cloud19 run|status|log|get|quota JOB` controls them on Kaggle, at most five processor jobs at once. `python -m skullbench.cloud here experiments/E019-breadth/kaggle JOB` runs the same job on this Mac. Its inputs are the copies in runs/kaggle that `.local/mirror19 JOB... data:NAME...` fetches once, and its output lands there too. The chip trains 24 pictures a second, Kaggle's two cards 27, and describes 40.
- **Live on 2 January, 19:20.** The short trainings are over. The larger DINOv3 at 320 pixels and rate 3e-4 won with 4,268, see the end of the protocol and [trials.csv](results/E019/trials.csv). *learn-huge* is its full training of 5,000 steps without the development finds, in the queue for Kaggle's graphics cards since 19:13, some 6 hours once it starts. It has to beat 2,424 of 2,931 with the naming step *drawers*. Then a second part with everyone goes on from its weights, the naming step learns from everyone, and the two locked tests are opened once. Teachers are described in one look, which cost 3 finds of 2,424. Naming steps are learned on this Mac, where they take 11 minutes. *learn-chips* waits in the queue of the TPU, which may take a day, and does the same trials and a full training by itself. Whichever full training comes first is used. `ship.py solo` packs a model with one encoder and gives the answers of the experiment on 381 of 381 finds tried.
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
- **No Google Cloud.** Ask before using any future credit. D017.

## Next prompt

Continue E019 on the branch exp/E019-breadth. The audit is done, see [research.md](experiments/E019-breadth/research.md) for the ranked ideas, the cheapest test of each and the result that ends it.
Make the identifier broad as well as accurate, see D020. The tool names 834 mammals with a place and 33 without.

Place, length and careful answers are done and shipped, see the [protocol](experiments/E019-breadth/protocol.md). What they lack is depth for thin names. The next steps, in this order.

1. The left-out finds have taught the naming step and the pair with 834 mammals is the default. The version before is kept as runs/models/world-pair-e18.npz.
2. Untuned DINOv3 as a third voice gains 0.7 points and close windows on teeth nothing, so neither joined. Tuned it is far ahead, and how to take it further is asked now.
3. 12,178 skulls among 36,165 new photographs are cropped and passed the look, nearly all white-tailed deer, raccoon, opossum and mule deer. They may teach in January and still need outlines.
4. **Museum pictures of the whole world.** The type skulls are laid, 6,882 pictures of 1,037 species. The other collections passed the look with 10,510 pictures of 965 species. Both runs of January learn from the first two thirds, and the last third, lay-drawers-last, passed the look and joins the final training. [Card](datasets/world-teachers.md)
5. **3D skulls.** 1,054 scans of 519 species are photographed, looked at and laid, Blair's renderings beside them. Blair's pictures get an arm of their own in the next training in any case. D023.
6. **New names join as a second layer**, `none@20>few@20` in thin.py. The locked finds of new names are opened once, for the models of January. A layer of the common names alone in front of both, `core20@20>none@20>few@20`, gains 31 northern finds and loses eight others, so it [failed its rule](results/E019/core.csv). January asks once more with the arm *common*. The rule is at the end of the protocol. Once the list is final, `names.py ARM.npz`, `sizes.py` and `pack.py` write names, lengths and places for all of it. That was tried for 2,300 species on 30 December. `ship.py join` puts the second layer into the model file. If no encoder of January wins, the new names join today's pair under the same rule.
7. The faster outline is decided and in the tool.
8. **January.** learn-scans is trained and scored, see above. On 2 January fetch learn-wide and learn-dino from Kaggle with `.local/mirror19`, run name-wide and name-dino here with `.local/here19` (40 minutes each), link their files into runs/E019/january
   beside the others, and score each encoder beside learn-scans. The rule for the pair stands in the protocol under *A second encoder of another kind*. The averaging (mean-three) is out.
9. **The final training.** learn.py with `everyone`, `enough=500` for the further finds of plentiful names, lay-drawers-last, outline-rest and the table *e19-final*, never e19-january, which lets 152 people of world-finds-v2 teach. The settings are those of *learn-final-check* with the encoder of the winner. All of it is on Kaggle. About 20 graphics hours are left for it. Then world-finds-v2 and unseen-names are opened, once.

The owner has accepted the licence of DINOv3, and timm/vit_large_patch16_dinov3.lvd1689m needs no form.

Never let the owner's own models teach, since they show skulls of the private test. They may serve as a further test from all angles.

The table of January is made by january.py, 31,762 photographs of 809 names with at most 500 finds of any name outside the north, with 438 records of AnimalClue set aside for the published comparison. thin.py scores every version, for example `thin.py FOLDER one:learn-scans.grey+learn-scans.colour`.

Freeze one setting, open world-finds-v2 once and report every species and view, old and new names apart, two photographs, strangers and my own skulls against E018 and against a general AI that names them blind, with and without place and length.
