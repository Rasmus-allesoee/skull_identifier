# State · 22 December 2026

**E014 complete · Thirty species, confirmed once on unseen finds. More finds per species is the next lever.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Current evidence

- [E014](experiments/E014-thirty/README.md) · 67% of species and 88% of families on 147 finds nobody had
  seen, the right species among the first two for 90%. The E013 recipe gets 60 and 82%. D014.
- Weak spots are raccoon dog 1/8, hare 2/6 and grey squirrel 3/8. Errors go to look-alikes.
- Finds per species still pay, 41, 56, 60, 67 and 74% with 1, 2, 4, 8 and 14 of them.
- Exact skull length names 45 of 48 weasels, stoats and polecats instead of 40. A rough guess is neutral.
- The owner's 13 listed skulls give 8 right from the photograph and 12 with the measured length.
- Stated shares matched the truth on listed species. **Unknown mammals are named 25 times out of 26.**
- The longer list costs old species. Finder foxes fell from 82 to 60 of 84.

## Setup and data

- No live jobs or cloud spend. About 30 GiB free. runs/weights holds 2.6 GB of encoders,
  runs/features the vectors of every set, runs/models/north-30.npz the fitted model.
- `python -m skullid PHOTO [--length MM] [--rough] [--box L,T,R,B]` names one photograph from below.
- src/skullid/ has the recipe (worlds.py), crop and close-ups (crop.py), length (evidence.py), names and
  families (species.py) and the command. src/skullbench/ has locked sets, embeddings, style and rulers.
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models. The Mac has 16 GB,
  so run one large encoder at a time, about one image per second.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md).
- The owner approved noncommercial and unlicensed photographs for local use on 22 December 2026.
  Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/ and runs/E014/own. Never use
  them as references. The other views in that folder are untested.
- **Reserve.** 87 reviewed finds, half "reserve" in E014's review.csv, were never encoded. The E014
  confirmation is spent and may serve as references. No unused finds of martens, weasels or red squirrels.

## Next prompt

Start E015. Give every species as many finds as we can get and see where the gain stops. Pool the E014
references, its spent confirmation and new uploads, aiming for 30 finds per species, first for
raccoon dog, hare, rabbit, grey squirrel, both seals, sheep, mink and dog. Lock at least ten new finders per
species for one confirmation before scoring, uploaded after 1 May 2024, including foxes. Use the frozen E014 setting as the
baseline. Then test whether a small trained layer on top of BioCLIP 2 beats averages once there is
enough data, and whether a class for "another mammal", built from many species outside the list, can
finally refuse strangers. Report every species, family, false alarms and the old species against E014.
