# State · 23 December 2026

**E015 complete · Thirty species with deep references and a small trained layer, confirmed once. Other views are next.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E015](experiments/E015-depth/README.md) · 79% of species and 92% of families on 164 finds nobody had
  seen, the right species among the first two for 88%. The E014 model gets 72 and 88%. D015.
- More finds still pay, 67, 70, 73% at 8, 15 and 30 per species, and 77% at 60 for the eight largest.
- Weak spots are red fox 5/12 and mink 4/10. Finder foxes fell from 60 to 47 of 84 in development.
- No unseen finds were left for bats, stoat, polecat, weasel, mole and red squirrel. Nine more species had one to three.
- "Another mammal" caught 72 of 145 unseen strangers while turning away 22 of 164 listed finds. Not
  adopted. The shipped threshold catches 40, so **about seven in ten strangers still get a name.**
- The owner's 13 listed cut-outs give 6 right from the photograph and 10 with the length, against 8 and 12.
- Exact skull length names 44 of 48 weasels, stoats and polecats instead of 40. A rough guess is nearly neutral.
- Stated shares matched the truth on listed species.

## Setup and data

- No live jobs or cloud spend. About 20 GiB free. runs/weights holds 2.6 GB of encoders,
  runs/features the vectors of every set, runs/models/north-30.npz the fitted model and
  north-30-E014.npz the earlier one.
- `python -m skullid PHOTO [--length MM] [--rough] [--box L,T,R,B]` names one photograph from below.
- src/skullid/ has the recipe (worlds.py), the trained layer (layer.py), crop and close-ups (crop.py), length
  (evidence.py), names and families (species.py) and the command. src/skullbench/ has locked sets, embeddings,
  held-out scoring (north.py), style and rulers. src/skullaudit/ has the iNaturalist search
  (finds.py) and the view model that ranks thumbnails (views.py).
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models. The Mac has 16 GB and slows down
  from heat, so run one large encoder at a time, about one image per second.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md) ·
  [deep finds](datasets/deep-finds.md).
- The owner approved noncommercial and unlicensed photographs for local use on 22 December 2026.
  Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/ and runs/E014/own. Never use
  them as references. The other views in that folder are untested.
- **Reserve.** Both E015 confirmation sets are spent and may join the references. data/raw/e015 and
  data/previews/e015-* hold 24,834 thumbnails and 13,109 larger previews, most of them views from above or the side.
- Observation.org, Paris, Berkeley and Chicago refuse automated access. Leave them alone.

## Next prompt

Start E016. Let the identifier name skulls seen from above and from the side as well as from below. Most
finder photographs show those views, and they are the only supply left for stoat, weasel, polecat, martens, otter
and red squirrel. First count usable skulls per species and view among the cached photographs. Lock an
unseen set per view before scoring, with whole observers on one side and at least ten finds per species
where they exist. Pool both spent E015 confirmations as references and keep the E015 setting as the baseline from below.
Compare one model for all views with one per view, and measure what a second view of the same skull adds. Look
closely at foxes against dogs and raccoon dogs. Test "another mammal" again on fresh strangers, and add moose, cattle,
goat, horse and fallow deer as names if they have enough finds. Report every species, every view and the
old species against E015. If the trained layer gains again, estimate what fine-tuning BioCLIP 2 on Google Cloud
would cost and ask before spending anything.
