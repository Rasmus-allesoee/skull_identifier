# State · 28 December 2026

**E018 is done and its pair of models is the default. E019 is running on exp/E019-breadth, and its research audit is done.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E019 audit](experiments/E019-breadth/research.md) · 81 sources and all 284 wrong answers. The right name was second or third in 231, and in 191 the two animals differ in size by a quarter or more. Broken skulls explain little.
- **A general AI ties with our pair,** 67 of 90 development finds each when it is given our 33 names. They fail on different skulls, and one of the two is right on 77. It is the rival in every later test, D021. [Answers](results/E019/rival.csv)
- **Place and a ruler together would carry a list of 97 names,** 87% on old names against 75% from the photograph alone. The lengths were made up and the place is one rough rule, so this is a guide and not a result.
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
- **Speed.** Loading takes 38 seconds on this Mac, the outline 8 to 20 per photograph and the two encoders with six looks each 27.

## Setup and data

- No spend. Kaggle has 6.9 of 30 GPU hours and 20 TPU hours until 2 January 2027 01:00. About 9 GiB free on the Mac.
- `python -m skullid PHOTO [PHOTO...] [--length MM] [--rough] [--box L,T,R,B]` names one skull, just under two minutes for two photographs with loading. The default is
  runs/models/north-33-pair.npz with bioclip25-colour.onnx and bioclip25-grey.onnx in runs/weights, 1.3 GB each. `--model runs/models/north-33-tuned.npz` runs E017 in 23 seconds.
- Run it with .local/torch and PYTHONPATH=src, since the outline needs torch. Use .venv for make check and .local/museum for scoring stored vectors.
- src/skullid/ has the recipe, the command and the pinned encoders. src/skullbench/ has locked sets, scoring (wide.py), museum crops without
  cards (cards.py), new grounds (ground.py), sheets for judging crops (look.py), the owner's test (own.py), words for a table (tell.py) and Kaggle (cloud.py).
- `.local/cloud18 run|status|log|get|quota` controls the jobs in experiments/E018-scarce/kaggle, `.local/push18 JOB...` starts them in turn and `.local/wait18 JOB N` waits and fetches. Run heavy work there.
- **One job is still queued,** arms-2 with seven grey variants on the TPU since 26 December. It can no longer change E018. Read it as a hint for the next training if it ever runs.
- The private Kaggle datasets hold every crop, outline, empty ground and teaching table. Keep them, storage is free.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md) ·
  [deep finds](datasets/deep-finds.md) · [three views](datasets/skull-views.md) · [tuning](datasets/tuning-photographs.md) · [outside iNaturalist](datasets/scarce-skulls.md).
- The owner approved all collected photographs for local use and for private training copies. Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/, runs/E014/own and runs/E016/own. Never use
  them as references and never upload them.
- **Reserve.** Every locked set is spent and may teach. No unseen test is left. 6,274 likely skulls from the sources reserved for the test of E018 were never judged and may teach once they are.
- iNaturalist, Observation.org, Artportalen's site, Paris, Berkeley, Chicago, London, MorphoSource and Naturalis's own server refuse automated access. Naturalis photographs come from Wikimedia
  Commons, with the project link as contact address, two at a time.
- **No Google Cloud.** Ask before using any future credit. The new Mac arrives on 5 January 2027 and is not planned for before. D017.

## Next prompt

Continue E019 on the branch exp/E019-breadth. The audit is done, see [research.md](experiments/E019-breadth/research.md) for the ranked ideas, the cheapest test of each and the result that ends it.
Make the identifier broad as well as accurate, see D020. The encoders already know 680 species and the tool names 33.

First the place. The finds have coordinates in runs/E017/leads.jsonl. Turn open GBIF counts per region into a mild prior with a floor, so that an imported skull can still win. Choose the floor on half of the finders, and test on the other half and
on regions left out, Europe apart from the rest. Find the longest list whose gain for new names is worth what the old ones lose. Name a species when it is sure, and genus or family otherwise. A rough rule gave 82% of old names on 101 names where the photograph alone gives 75%,
and family is right for 95%. mistakes.py in the experiment holds that baseline.

Then length. Measure at least 60 finds with a ruler, coin or hand in the picture by eye and see whether half of the simulated gain holds. Ask for a length only when it can change the answer. Typical lengths of new names come from MammalBase or, until then, from body mass to about 15%.

**Before 2 January 01:00, while 6.9 free GPU hours last,** three cheap tests of a better eye. Mix the weights from before and after tuning, 1 hour. Take a close look at the teeth, 1 to 2 hours. Add DINOv2 and DINOv3 untuned as a third eye, 1 to 2 hours.
The owner has accepted the licence of DINOv3, and timm/vit_large_patch16_dinov3.lvd1689m needs no form. Tune a third encoder only if the untuned one gains a point.

Then 3D skulls, for as many species as there are. Search for them exhaustively first, as [audit.md](experiments/E019-breadth/audit.md) describes. Put all 16 species of [Blair and others](https://doi.org/10.1371/journal.pone.0329482) on Kaggle and add what the search finds. Downloads from Sketchfab need the owner's token. Render them on the grounds of finds under
varied light and angles. Before they teach everything, hide the finds of fox, coyote, skunk, bobcat, black bear and mink and see how much the renders bring back beyond museum photographs. Fox alone stands at 98 of 188. Render close relatives the same way, or none.
Never let the owner's own models teach, since they show skulls of the private test. They may serve as a further test from all angles.

Then one training round on the free Kaggle hours after 2 January. Judge the 6,274 unjudged likely skulls by eye, and take in the marked deer, raccoon and opossum we left out and the paper figures for names without photographs. Let them and all spent sets teach, and set 600 finds of whole finders aside before anything is trained,
old and new names both. Check their names by eye, since about 16 of the 284 mistakes were faults of the test. Take the skulls of AnimalClue's test part first, about 513 records of 151 species with the file list open, so that the result can be set beside the only published benchmark. Those finds have taught E017 and E018, so train the recipe of E018 again without them as the baseline. Try once whether one encoder that sees half of its pictures in grey can do the work of both,
whether small added weights do better than tuning 12 blocks, and whether a small network taught by the pair comes within 3 points, since the pair is slow.

Freeze one setting, open the 600 finds once and report every species and view, old and new names apart, two photographs, strangers and my own skulls against E018 and against a general AI that names them blind, with and without place and length.
