# E013 · Does skull length help, and which recipe survives real finds?

Written before any encoder saw a fresh skull and before any length was combined with an
image score. All recipes use the E012 encoder and style suppression fitted on Naturalis.

## 1. Skull length as a second input

**Lengths.** Every Naturalis photograph shows a ruler or 1 cm grid paper. Length is the
extent of the reviewed skull mask along its long axis. Smithsonian squirrels were measured
in E012. Fresh museum weasels, one marten and one squirrel also show a scale.

**Model.** Log length is normal for each species, with the Naturalis mean and one spread
shared by all species. Measurement error widens it. Five percent of the probability is
spread evenly from 5 to 1000 mm, so a mistyped length cannot veto a species. The image
score becomes a probability through one temperature, fitted on Naturalis with each skull
left out. The two are multiplied. A missing length changes nothing.

**Conditions.** Exact means the measured value with 3% assumed error. Rough means 15%
error, integrated over an even grid of 41 quantiles instead of random draws. The model is told
which one it gets. Also test a length that is wrong by a factor 1.5 but called exact.

**Where.** Naturalis with each skull left out, between RMNH and ZMA, and the 37 Smithsonian
squirrels, where the length model has seen only Naturalis. Those squirrels are spent, so
they are development evidence. Finds carry no length, so any gain there is simulated from
the Naturalis spread and labelled so.

**Keep it as an optional input if** exact length loses no more than one skull in any
species inside Naturalis, wins at least three Smithsonian squirrels, and rough length is
no worse than no length on either.

## 2. A fresh test

**Sources.** iNaturalist finds annotated as bone, in the Skulls and Bones project, or with
"skull" in the text, under any licence. The owner approved noncommercial and unlicensed
photographs for this local, nonprofit work. No photograph is published. Nobody whose skull
was scored before is included. Foxes are the first 150 by hash. Museums skipped in E011
for their licences add weasels.

**Picks.** One photograph per record that shows the skull from below, chosen from thumbnails.
Hold a skull if it is not seen from below, is covered by skin or soil, or if the pictured
animal or its locality contradicts the label. "Hard" marks oblique, damaged, dirty, partly
hidden or jaw-attached skulls. Decisions are in review.csv, the set in
datasets/fresh-palatal-v1.sha256.

**Recipes, both fixed by E012.** BioCLIP 2, suppressed, Naturalis references only.
RGB crop against skull-on-black, each with the shrinkage E012 chose on Naturalis. DINOv2-S
on RGB is the reference, plain BioCLIP 2 a control.

**Score.** Mean recall over five species: fox, stone marten, pine marten and red squirrel
from finders, and weasel from museums and finders. All ten labels compete. Report every
species and family with 95% intervals, clear and hard skulls, research-grade labels alone,
and finds uploaded after BioCLIP 2's snapshot of 1 May 2024.

**Choice of input.** Take the higher score. Within three points take RGB, which needs no mask.
The winner must not be more than three points worse on family. Both recipes were complete
before scoring, so each score is a fair estimate. Picking the better of two adds slight optimism.

## 3. Added references, left in and left out

Add each source to Naturalis alone, then all of them: Smithsonian, earlier small museums,
earlier finds, fresh finds, and fresh museums. Test every added source twice.

- **Out.** On skulls from all other sources. What a new user with a new style would get.
- **In.** On its own skulls, without the tested skull and everything by its observer.
  What a source does to its own kind, where it can turn into a shortcut.

Adopt added references only if the five-species score with the tested source left out is
no lower than with Naturalis alone, no species loses more than one skull with sources left
in, and at most one more skull is falsely called a fox either way.

## Afterwards

Freeze one input, one reference bank and the length rule in frozen.json. Everything else,
such as learning style from real finds, is exploratory. The fresh set is then development
data. No fresh martens, weasels or red squirrels remain on iNaturalist for a second test.
