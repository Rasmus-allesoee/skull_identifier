# E011 · Does it work outside Naturalis?

**Only about half as well. A small independent benchmark is feasible for four
species, and the current reference fails much of it.** Skulls it identifies
73–100% of the time inside Naturalis fall to 45% mean recall in other museums
and 47% on red foxes photographed by finders. Part of the fox failure is a
shortcut: every fox in our reference bank lies on blue grid paper.

[Protocol](protocol.md) · [Coverage](../../results/E011/coverage.csv) · [Review](review.csv)
· [Panels](../../results/E011/panels.csv) · [Species](../../results/E011/species.csv)
· [Predictions](../../results/E011/predictions.csv) · [Shortcut test](../../results/E011/shortcut.csv)

## What we could build

52 palatal skulls, one photograph each, frozen at f947bdc before any embedding.
None shares a file, link, crop or record with the 106 Naturalis references.
One was withdrawn after scoring because its label is wrong, leaving 51.

| Label | Museums | Finders | Main gap |
| --- | ---: | ---: | --- |
| Red fox | 10 | 17 | Museum foxes mostly North American |
| Plantain squirrel | 11 | 0 | One museum and photographic series, 20 more in reserve |
| Slender squirrel | 6 | 0 | Same series. No reserve |
| Red squirrel | 2 | 1 | |
| Stone marten | 0 | 2 | Paris holds more, access refused |
| Pine marten, least weasel | 0 | 1 each | Oslo shows skulls in boxes or drawers |
| All three bats | 0 | 0 | No credible open skull photograph obtained |

Cached E001 leads understated the supply. 63 metadata requests, 414 thumbnails
and 54 full photographs (20 MB) sufficed. Media are CC0 or CC BY.
MCZ, INHS and CHAS hold more foxes and weasels under noncommercial terms.

## Result

Correct species with every reference used and all ten labels competing.

| Panel | Naturalis, one left out | RGB reference | RGB + silhouette |
| --- | ---: | ---: | ---: |
| **Museums, mean of four species (29)** | **88%** | **45%** | **49%** |
| Plantain squirrel | 73% | 3/11 | 5/11 |
| Slender squirrel | 91% | 2/6 | 0/6 |
| Red squirrel | 90% | 2/2 | 2/2 |
| Red fox | 100% | 2/10 | 5/10 |
| **Finders, red fox (17)** | **100%** | **8/17** | **9/17** |

The Naturalis column is for RGB. Intervals are wide: 95% ranges are 26–69% for
RGB finder foxes, 6–51% for museum foxes and 10–57% for plantain squirrels.

- **Decision.** The challenger gained in both panels but lost both slender
  squirrels that RGB had right. The frozen rule therefore keeps RGB.
- **Errors.** Wrong foxes mostly became stone martens. Wrong plantain squirrels
  mostly became red squirrels, so the family stayed right for 10 of 11.
  Both field stone martens were right with RGB and wrong with the challenger.
  The pine marten and the finder's red squirrel were wrong in both.
- **Condition.** Clear and hard finder foxes scored alike (5/11 and 3/6).
  Turning snouts left did not change the RGB fox count (8/17). Damage and
  orientation are not the main problem here.
- **Depth.** One, two and eight references per species gave 29, 34 and 43% on
  the museum panel. More Naturalis examples still help, from a low level.

## Why foxes fail (post hoc)

All eight reference foxes are on blue grid paper. One of the other 98
references is too, a red squirrel, and it is the only non-fox the RGB model
calls a fox. E006 had noted this for its first three foxes, but the
warning never reached later handoffs.

| Input on both sides | Within Naturalis | Museum foxes | Finder foxes | Museum squirrels |
| --- | ---: | ---: | ---: | ---: |
| RGB crop | 88/106 | 2/10 | 8/17 | 7/19 |
| Skull on black | 87/106 | 8/10 | 9/17 | 6/19 |

- Blacking out the background recovers museum foxes at almost no cost inside
  Naturalis, so the grid explains most of that drop. It does not fix squirrels,
  already on black on both sides, or finder foxes. E008 still favours the crop
  by about 3 points across collections with foxes left out (56.2 against 53.2%).
- Tight crops and resolution are not the cause. Padding or shrinking moved each
  species by at most two skulls.
- Subtracting the bank mean looked like a fix, with 9/10 and 14/17 foxes, but it
  also called 6 of 19 museum squirrels and one finder squirrel foxes. RGB
  called none of them foxes. It moves the bias rather than removing it.
- These checks were chosen after seeing the errors. Treat them as leads.

Earlier averages do not rest on foxes. E009's reference scores 58.0% with them
and 58.9% without. Its fox rows, and any fox recall inside Naturalis, are not
evidence of fox anatomy.

## Label and access problems

- Two USNM squirrel records carry photographs of other animals. Tooth rows gave
  them away and the museum's own image titles agree: a treeshrew (*Tupaia tana*,
  USNM 101604) and a brown rat (USNM 144202). GBIF reports both as squirrels.
- Paris lists skull MO-1997-1828 as a brown long-eared bat, yet it came from
  Curitiba in Brazil. It is the [holotype of *Histiotus velatus*](https://mammaldiversity.org/taxon/1005560),
  a South American bat first named *Plecotus velatus*. We noticed only after scoring.
  Both methods had called it a pipistrelle. It is withdrawn from every table.
  The four-species mean and fox results, hence the decision, are unchanged.
- Origins of the other museum skulls and the 106 references were then checked.
  One Naturalis plantain squirrel is recorded from the Netherlands, so probably
  captive or imported. Nothing else conflicts with the species' range.
- iNaturalist's name search for pine marten also returned stone martens,
  American martens and fishers. Labels now come from the observation itself.
- Two Oslo records of different species share one drawer photograph.
- The Paris host answers automated requests with a bot challenge and Berkeley's
  resets the connection. We did not work around either. Two scored skulls
  (11-34, 11-37) use 300 px copies GBIF had already served.
- Six of 58 selected photographs were held: two wrong animals, two with labels
  touching the crop, one without a palate and one side view.

## Limits

One AI review, no expert check. Finder labels are community identifications,
often made from these same photographs. All 19 Smithsonian squirrels are type
specimens, 17 from Southeast Asia, mostly small islands. Regional variation and
photographic style are therefore entangled. One species dominates the finder panel. No estimate for
finder photographs in general, unfamiliar species or confidence. All 51 are now
development data.

Untouched for a later test: 20 plantain squirrels (runs/E011/reserve.json) and
102 finder fox observations outside the salted sample of 60.

## Replay

Offline from local caches. --fetch is needed only for a first acquisition.

```sh
export PYTHONPATH=src OMP_NUM_THREADS=2
E=experiments/E011-independent
P=.local/e006/bin/python
$P $E/select11.py && $P $E/freeze11.py
$P $E/encode11.py && $P $E/score11.py
$P $E/diagnose.py && $P $E/shortcut.py
```

Encoding takes 31 s and scoring 12 s on the Intel Mac. bank.py built the locked
reference bank once from the E006–E009 caches.
