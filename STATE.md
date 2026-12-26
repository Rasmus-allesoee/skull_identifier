# State · 26 December 2026

**E018 under way, see below. E017 is still the default model, confirmed once.**
The goal is reliable identification of unfamiliar skulls in user photographs, ranked species
suggestions and a calibrated higher-taxon fallback.

## Live: E018, second part

Rules, results and counts are in the [protocol](experiments/E018-scarce/protocol.md). The next prompt at the end of this file is the brief of E018 and is being worked on.

- **Pasting museum skulls failed its rule in all three trained runs that used it.** The fourth run brought back 155 of 339 finds but cost the others 1.5 points, half a point too much.
- **The model leans on the ground.** With another finder's ground 264 right answers of 319 fall to 180. The next training must break that.
- **What helps.** A photograph competes only with species that its own kind has, `prior` in skullbench.tune and skullbench.wide.
- **Locked and unscored:** scarce-finds-v1, scarce-collections-v1 and scarce-strangers-v1. Teachers: scarce-teachers-v1 and -v2.
- **Pasting barely helped against the ground.** On another finder's ground the second and fourth run get 142 and 157 of 277 where their own ground gives 223 and 221.
- **Outlines come from a vote of three models**, BiRefNet general, BiRefNet dynamic and SAM 2.1 guided by words. It cuts 2 of 96 finds wrong, dynamic alone 4 and
  lite 10. Table in the protocol.
- **The outlines are done and good.** 23,358 photographs have one. 484 random cut-outs were judged by eye, none is cut wrong and 29 have a small flaw.
- **The scarce museum skulls are pasted**, 5,250 pictures of 1,750 skulls in runs/E018/lay. 96 were judged by eye and are sound.
- **The ground hardly matters any more.** On another finder's ground free-a names 239 of 304 finds and E017 169. On their own ground they name 248 and 252.
- **free-a misses one condition by one find.** With the photograph and the skull alone together, and no pasted picture in the naming step, its mean is 0.832 against 0.809 for E017. It names 13 of
  the 44 scarce finds, and 14 are needed. The locked test stays closed.
- **Why, so far.** A museum polecat never competes with a finder's mink, and broken skulls are hard. The camera's angle is not the reason.
- **On Kaggle:** gap-shared and gap-broken, one remedy each, with their rules in the protocol. free-b and worth-b are defined and wait for them.

Next steps:

1. Judge gap-shared and gap-broken by their rules in the protocol, against 189 of 339 for free-gap. Without pasted pictures free-gap has 186 and a mean of 0.771.
2. Put what is kept into the settings of free-b, about 3.3 GPU hours, and average its weights with free-a. Judge that by the same three conditions, worth-b scores the ground test.
3. If it passes, free-final teaches everyone and describes the locked photographs. Write frozen.json with freeze18.py, commit it, run confirm18.py once and read it with tell18.py.
4. If the skull alone or both wins, the identifier needs an outline model on the owner's Mac, and the locked photographs must be cut out by that same model.
5. Export, report every species and view, two photographs, strangers, the ground test and the owner's skulls. Then README, index, D019, lessons and a new brief.

`.local/cloud18 run|status|log|get|quota` controls these jobs, `.local/push18 JOB...` starts them in turn and `.local/watch18 JOB N` waits. Artportalen was searched
with the owner's key and holds almost no skull photographs. Its site turns programs away, so no picture was fetched.

## Current evidence

- [E017](experiments/E017-tuning/README.md) · On 546 fresh photographs of finds it gets 88% of species from below, 92% from above and 82% from the
  side, families 93%. The E016 model gets 77, 83 and 70% there. On the test of E016 again it gets 85% on average against 71%. D018.
- About half of the gain is the newer encoder and half is tuning it on 30,205 photographs. The best untrained arm gets 82%.
- **Two photographs of one skull are right for 95% of fresh pairs**, one for 88%.
- "Another mammal" refuses 275 of 349 fresh strangers and turns away 71 of 546 listed finds. Goats are the main gap, 24 of 55 become sheep.
- **Finds of stoat, weasel and polecat are 0 of 7**, nearly all called mink, although 114 to 227 museum skulls of each teach. Pine marten is
  2 of 8. Red squirrel and bats have no unseen photograph. In development red squirrel was 1 of 9, called grey squirrel.
- Hare 14 of 22 mixes with rabbit, red deer from the side is 9 of 20 and stone marten 6 of 12.
- The owner's 13 listed cut-outs give 9, 10 and 10 right from one side, 13 from below and side together, and 13 with the length from most views.
- A share above 90% was right 367 of 368 times for listed animals. Ten of 620 strangers got one too.

## Setup and data

- No spend. Kaggle has 22.1 of 30 GPU hours until 2 January 2027 01:00. About 10 GiB free on the Mac.
- `python -m skullid PHOTO [PHOTO...] [--length MM] [--rough] [--box L,T,R,B]` names one skull, 23 seconds for two photographs. The default is
  runs/models/north-33-tuned.npz with runs/weights/bioclip25-skulls.onnx, 1.3 GB. `--model runs/models/north-33.npz` runs E016.
- src/skullid/ has the recipe, the command and the pinned encoders. src/skullbench/ has locked sets, scoring (wide.py), museum crops without
  cards (cards.py), sheets for judging crops (look.py), the owner's test (own.py), words for a table (tell.py) and Kaggle (cloud.py).
- Use .venv for make check and .local/e006 with PYTHONPATH=src for models. `.local/cloud run|status|log|get|quota` controls the jobs in
  experiments/E017-tuning/kaggle. Run heavy work there, since other projects share this Mac.
- The private Kaggle datasets hold every crop, the teaching table and the original museum photographs. The runs tune-c to tune-final keep
  their weights. Keep them, storage is free.
- Cards with confounds: [references](datasets/naturalis-palatal.md) ·
  [panel](datasets/independent-palatal.md) · [confirmation](datasets/confirm-fox-squirrel.md) ·
  [fresh](datasets/fresh-palatal.md) · [thirty species](datasets/north-mammals.md) ·
  [deep finds](datasets/deep-finds.md) · [three views](datasets/skull-views.md) · [tuning](datasets/tuning-photographs.md).
- The owner approved all collected photographs for local use and for private training copies. Never publish the photographs.
- The owner's own skull photographs are a private test in agent_context/, runs/E014/own and runs/E016/own. Never use
  them as references and never upload them.
- **Reserve.** The four locked sets of E016 and E017 are spent and may teach. Every iNaturalist record of the 33 names marked as bone until December 2026 has
  been sorted, so new finds of them come only from new uploads or other sites.
- Observation.org, Paris, Berkeley, Chicago and Naturalis's own server refuse automated access. Naturalis photographs come from Wikimedia
  Commons, with the project link as contact address, two at a time.
- **No Google Cloud.** Ask before using any future credit. The new Mac arrives on 5 January 2027 and is not planned for before. D017.

## Next prompt

Start E018. Make the scarce species work on photographs by finders. These are stoat, weasel, polecat, pine marten, red squirrel, mole, hedgehog and
bats. The identifier learned from hundreds of museum skulls of some of them and still fails on finds.

First search wider for real photographs of them, since iNaturalist is used up. Try Wikimedia Commons, Flickr, GBIF media from other museums,
Arter.dk and Artportalen. Read each robots.txt first, count before fetching, and judge a random sample of every source by eye.

Then find out why museum skulls do not carry over, on species where we can measure it. Take the finds of fox, badger and stone marten away from the
teachers, keep their museum skulls, and see how far finds of them fall. Then paste the cut-out museum skulls onto backgrounds from finds, with changed
light, sharpness and angle, and see how much comes back. Do this untrained first, then with at most four tuned runs on the free Kaggle hours.

If it brings back at least a third of what was lost without costing the other species a point, train on everything, with the
spent tests of E016 and E017 as teachers. Lock new finds before that, and every scarce skull that can be found from sources that never taught. Add goat as a
name if it no longer costs sheep. Confirm once and report every species and view, two photographs, strangers and my own skulls against E017.
