# State · 23 December 2026

**E016 complete · One model names skulls from below, above and the side, confirmed once. Tuning the encoder is next.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E016](experiments/E016-views/README.md) · On 533 unseen photographs of the thirty shared names it gets 81% of species from
  below, 74% from above and 61% from the side, families 86%. The E015 model gets 80, 67 and 55%. D016.
- **A second photograph of the same skull adds about ten points**, 71 to 81% on unseen skulls. Nobody has to state the view.
- 33 names. Moose, cattle and horse joined with 68 of 101 unseen right. Goat takes sheep and fallow deer is too rare, so both stay off.
- Weak spots are the side view of otter 0/7, stone marten 2/7 and pine marten 1/5, and sheep, red deer, hare and rabbit.
- Foxes are 32 of 42 on unseen photographs, the same as E015. Without the repairs they would be 24.
- "Another mammal" refuses 172 of 284 strangers and turns away 92 of 634 listed finds. **Four in ten strangers still get a name.**
- The owner's 13 listed cut-outs give 7 right from below, 12 from below and side together, and 13 with the length.
- Exact length names 44 of 48 weasels, stoats and polecats from below instead of 36. Stated shares match the truth.
- Still nearly untested on finds are stoat, weasel, polecat, mole, hedgehog, red squirrel and bats.

## Setup and data

- No live jobs or cloud spend. About 15 GiB free. runs/weights holds 2.6 GB of encoders, runs/features the vectors of
  every set, runs/models/north-33.npz the fitted model and north-30.npz the one of E015.
- `python -m skullid PHOTO [PHOTO...] [--length MM] [--rough] [--box L,T,R,B]` names one skull. Several photographs of it are joined.
- src/skullid/ has the recipe (worlds.py), the trained layer (layer.py), crop and close-ups (crop.py), length
  (evidence.py), names and families (species.py) and the command. src/skullbench/ has locked sets, embeddings,
  held-out scoring for several views (sides.py) and for palates as in E015 (north.py), style and rulers. src/skullaudit/ has the
  iNaturalist search (finds.py) and the models that sort thumbnails (views.py).
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models. The Mac has 16 GB and slows down
  from heat, so run one large encoder at a time, one image in one to two seconds.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md) ·
  [deep finds](datasets/deep-finds.md) · [three views](datasets/skull-views.md).
- The owner approved all collected photographs for local use on 22 December 2026 and for training on 23 December.
  Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/, runs/E014/own and runs/E016/own. Never use
  them as references.
- **Reserve.** Both E016 confirmation sets are spent and may join the references. E015 looked at the first 600 records of each common
  species. 6,400 more marked records of fox, dog, cat, boar and roe deer are cached as metadata only. Naturalis has hundreds of side views of
  weasel, polecat, stone marten, mole and fox that were never used.
- Observation.org, Paris, Berkeley and Chicago refuse automated access. Leave them alone.
- **No Google Cloud.** The owner said no on 23 December 2026. Fine-tuning is estimated at 20 hours on one L4, not measured.
  Free Kaggle GPU hours are proposed and a faster Mac arrives in early January 2027. D017. No account, token or upload exists yet.

## Next prompt

Start E017. Tune BioCLIP 2 itself and see whether it beats the frozen encoder, without spending anything.

First the data, on this Mac. Lock a new unseen set from fresh finders after 1 May 2024, with at least ten skulls per species
and view where they exist, and prefer finders who show two or more sides. Use the marked records beyond the first 600 per species.
Deepen the references for the weak side views, otter, martens, mink, sheep, red deer, hare and rabbit, with Naturalis side views
for the mustelids, and test each source left in and left out. Try whether turning every skull the same way up helps.

Then the training, with one script that runs on Kaggle's two T4 cards and on the new Mac. Measure the speed of both on the same small
subset before anything long. On Kaggle use a private dataset with every reference photograph, but not my own skulls, which stay
a private test. Keep each run under 12 hours with checkpoints, and delete the dataset afterwards. Train the last blocks of
BioCLIP 2 on three folds of finders, and stop after the first fold if it gains less than two points over the frozen E016 setting on the
same photographs.

Freeze one setting and confirm it once. Report every species and view, two photographs together, strangers, foxes and my own skulls
against E016.
