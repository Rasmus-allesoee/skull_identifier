# E018 · Can the identifier learn scarce species that hardly anyone photographs outdoors?

Written on 24 December while the search ran, before any new photograph and any pasted picture was scored. The gap itself and the repairs that only move
vectors had been scored by then, since they need nothing but what E017 left behind. Counts are filled in when the sets are locked.

## Questions

1. Where are photographs of stoat, weasel, polecat, pine marten, red squirrel, mole, hedgehog and bats that E017 did not have?
2. Why does a museum skull teach so little about a find, and can pasting it into a finder's photograph repair that?
3. Does a model trained on all of it beat E017 on new finds, and on the scarce species in particular?

## Search

Every source is asked for its robots.txt first. A site that turns away everybody, names our kind of agent or asks that its pictures train no
model is left alone, also when a copy of its pictures lies elsewhere. Lists are counted before anything is fetched. The sorting model of E017 looks at small
versions and never sees a name, and a person judges a random sample of at least 96 crops from every source.

## The museum gap, on species where it can be measured

Fox, badger and stone marten have many finds and many museum skulls. Their finds are taken away from the teachers and only their museum
skulls stay. What finds of them lose is the gap. All spent tests count as development here, 2,133 finds of the 33 names.

Repairs are first tried on the frozen BioCLIP 2.5, where a run takes seconds, and then with at most four tuned runs.

- Moving the vectors. The shift between museum and finds, measured on other species, is removed or added.
- Moving the picture. The museum skull is cut out and put where a finder's skull lay, with that photograph's ground, light, colour, sharpness and tilt.
  Grounds are drawn at random among all species, so no ground stands for a name, and never from development or locked finders.

## Rules, written before the first pasted picture was scored

- A repair passes if it brings back at least a third of what fox, badger and stone marten lost and the other species lose less than one point.
  What was lost is counted in finds of the three species together, and each species is reported. Made explicit after a first untrained trial, whose pasted
  pictures shared a handful of grounds by mistake.
- Only then is one model trained on everything, with the spent tests of E016 and E017 among its teachers.
- Goat joins the names if sheep then loses no more than one find in twenty and the mean does not fall by a point.
- American ermine was one species with the stoat until 2021. It may teach as stoat if the scarce species gain and the mean loses less than one point.
- At most four tuned runs are compared, and the number is reported. The owner lifted this limit on 24 December at 23:00, while the fourth run was
  training and before it had a result. The other rules stay, and every run is still reported.

**Untrained result, 24 December.** Museum skulls alone name 3 of 339 finds of the three species, against 244 with their finds. Moving vectors names at most 33.
Pasting every museum skull into four finds brings back 127, 57 foxes and 70 badgers and no stone marten, and costs the other species 0.4 points. That passes, so
two tuned runs of 2,000 steps follow, one with museum skulls alone and one with the pasted pictures.

**First two tuned runs, 24 December.** The same encoder tuned with the finds of E017 names 280 of the 339. Museum skulls alone name 4, pasted ones 72, and
the other species lose 1.8 points. That is a quarter of what was lost, so pasting as first done **fails** once the encoder learns. The missed foxes are called
dog and raccoon dog, two species without a single museum or pasted picture. Only 15 species had been pasted, so the pasted look itself could be learned
as a hint about the name.

**Third tuned run, written before it was scored.** Skulls of finders of all species are cut out and pasted the same way, up to 60 per listed species and view and
four per other species, twice each. They make up 40% of what the encoder sees of a species' finds, and the naming layer does not see them. Everything else
is as in the second run, and the same rule decides. Weights halfway to the untrained encoder are scored too, as a second reading that does not decide.

**Third tuned run, 24 December.** It names 75 of the 339, against 4 without pasting and 280 with finds, and the other species lose 3.1 points. Halfway weights name
121 and cost 3.8 points. It **fails**, and a neutral pasted look was not the cure. Laying the untrained and the tuned vectors end to end gives
no more than the better of the two, and 0.6 points when all finds teach. Pasting stays out of the encoder.

**What is left to test, written before it was scored.** Of 44 spent finds of stoat, weasel, polecat, pine marten and red squirrel the encoder of E017 names 7, and
nearly every miss is the look-alike that finders photograph often. In E017 that look-alike had almost no museum skulls, 10 of mink against 397 of stoat, so
ground and light gave the name away. The new teachers hold 110 mink, 123 martens and long-tailed weasels from America and red squirrels from Tallinn.

- First without tuning, on the encoder of E017. New teachers, a second naming step that only knows one family, and both.
- Then the fourth and last tuned run, the recipe of E017 with the new teachers, and with a family step or pasted pictures only if those helped untuned.
- It passes if at least a third of the 37 missed scarce finds are named, that is 20 of the 44, and the other species lose less than one point against E017 on
  the same finds. Then one model is trained on everything and takes the locked test.
- If it fails, no model is trained, the locked sets stay locked for a later experiment and the identifier of E017 stays.

**Changed at 22:25 on 24 December, before the fourth run started.** Untuned, the new teachers and the family step name 8 to 11 of the 44, so they are no cure.
Another cause showed up. A find of a mink competes with stoat while the model learns, although finds of stoat hardly exist, so the model learns that whatever looks like a find
is no stoat. The remedy lets a photograph compete only with species that its own kind has, finds, museum photographs or pasted pictures. In the naming step alone it
lifts the untrained encoder with pasted skulls from 138 to 180 of the 339 and the second tuned run from 74 to 93. The others lose 0.6 points in the first and gain
1.2 in the second.

The fourth run therefore builds the remedy into the training and goes back to fox, badger and stone marten, because 339 finds can show what 44 cannot. It has
2,000 steps, pasted museum skulls, a fifth of a species' finds cut out and pasted as well, and the remedy in the naming step. **The first rule decides**, against museum skulls
alone at the same number of steps. At least 92 of the 276 lost finds must come back, that is 96 named, and the others may not fall below 0.838. The test on 44 scarce finds above
was not run and does not decide.

**Fourth tuned run, 24 December.** It names 155 of the 339, 151 of the 276 lost, more than twice any run before. The others reach 0.833 where the rule asks for 0.838, a
loss of 1.5 points. It **fails** by half a point. The correction works, its price is slightly too high at 2,000 steps, and the rule is not bent.

## How much the ground decides, 24 December

The owner asked whether the model leans on the background. It does. 319 spent finds with a clear outline, the encoder of E017 before it saw their finders, and nothing changed but
the ground:

| Ground | Right |
| --- | ---: |
| its own | 264 |
| plain grey | 219 |
| plain black | 211 |
| another finder's | 180 |
| its own, with the skull taken out | 50 |

The cut-out is the same in the three middle rows, so grey against another finder's ground, 39 finds, is the ground alone. Part of the first drop is the cutting itself.

## Second part, planned before any of it was trained or scored

The owner lifted the limit of four runs and asked for the strongest model. Pasting as a repair for museum skulls stays failed under its own rule. The next runs ask something
else, whether a model that cannot use the ground names finds better, and they are judged against E017 on the 2,133 spent finds with all finds back in the teachers.

- **Teachers.** Those of E017, 408 and 436 new museum photographs, 258 of them stoats from Vancouver on the cloth of the 110 mink. American ermine teaches as stoat, one species until
  2021, which gives stoat 31 finds instead of 2.
- **Ground.** Every skull with a clear outline is laid on another ground each time it is drawn, on that of another finder or on an even one of any colour. Finds keep their own
  ground in 40% of the draws and museum skulls in 20%. Changed before anything was trained, see below.
- **Correction.** A photograph competes only with species that its own kind has. There are two kinds now, finds and museum skulls, whatever ground they lie on.
- **Steps.** 6,000 instead of 4,500, since the task is harder.
- **It passes** if the mean over species and sides is not below the 0.809 of E017, at least 14 of the 44 scarce finds are right instead of 7, and at least 222 of the
  319 are right on another finder's ground instead of 180. All three must hold.
- Then the same settings teach one model with the spent tests as well, and it takes the locked test once, against E017. The ground test and the owner's skulls are reported beside it.
- If it fails, what failed decides the next run, every run is reported, and the locked test stays closed.

**Changed on 25 December, before anything of this part was trained.** The ground test on the second and fourth run shows that pasting barely helped against the ground. On another
finder's ground they get 142 and 157 of 277 where their own ground gives 223 and 221. Three things differ from the first plan:

- A vote of three models replaces the small outline model, see the next section.
- The outline and the empty ground are stored, and the picture is put together while the encoder learns. Nothing is seen twice, instead of three or four times.
- The skull alone on grey is a second way of looking at a photograph, for teachers and for tests. The photograph, the skull alone and both together are scored on development
  finds, and the best of the three is frozen with everything else.

Beside the long run, a short one of 2,000 steps goes without finds of fox, badger and stone marten. It is compared with the 155 of 339 of the fourth run and decides nothing about
the three conditions, but it shows with 339 finds what 44 scarce ones cannot.

**Second change, at 05:14 on 26 December, after the short run was scored and before the long one was.** The ground test of 24 December cut the skulls out with the small outline
model. Of 30 finds that the short run lost on another ground about eight are damaged, with horns or most of the skull missing or a second skull left in the ground. An
encoder that ignores the ground still fails those, so the test is made again with the voted outlines by grounds18.py.

- The same finds, 304 of the 319 whose voted outline is believed. The other ground belongs to another species, and of forty random ones the one is taken that shows the least of the
  patch where its own skull lay, 2.6% of the picture in the median. 32 random finds were looked at, and every skull is whole.
- "Other" are grounds on which teachers lie too, as before. "Unseen" are those of other tested finds, which is what a user sends.
- The third condition keeps its meaning. 222 was half of the way from 180 back to 264. On the new pictures the run must again close at least half of the gap that E017 shows there
  between its own ground and another finder's. The way of looking that wins is the one judged, and the skull alone is cut out of the changed picture itself.
- The old test is reported beside it with its old bar of 222.

**The short run without finds of fox, badger and stone marten.** The photograph and the skull alone together name 189 of 339, against 155 for the fourth run, and the other species fall from
0.833 to 0.824. Badger 94 of 122, fox 95 of 188, stone marten 0 of 29.

**The long run, scored at 06:40 on 26 December, fails the second condition.** The locked test stays closed.

| 2,135 spent finds | Mean | Right | Scarce, of 46 |
| --- | ---: | ---: | ---: |
| E017, on 2,133 of them | 0.809 | 1,821 | 7 of 44 |
| Photograph | 0.808 | 1,817 | 6 |
| Skull alone | 0.800 | 1,782 | 16 |
| Both together | **0.824** | **1,839** | 5 |

Both together is the best way of looking, so it is the one judged. What the errors say:

- **The right species is close.** It is among the first two answers for 29 of the 46. In photographs by other museums the same model names 8 of 8 stoats and 15 of 16 pine martens.
- **The angle is not the reason.** 105 finds of fox and badger from the short run were sorted by eye without seeing the answers. Straight ones are right in 41 of 56, turned ones in 24 of 36.
- **Broken skulls are hard.** 3 of 13 are right in the short run and 8 of 13 in the long one, where whole skulls reach 87 of 92.
- **The correction has a price.** A museum skull on a finder's ground still counts as a museum photograph. A museum polecat therefore never competes with a finder's mink, and nothing teaches the
  difference between them. A specialist for stoat, weasel, polecat and mink alone gets hardly above chance on the same vectors.
- **A bonus for species with few finds is no cure.** Chosen on half of the finders and scored on the other half it gives 10 of 46 and leaves the mean where it was.

**The new ground test, 304 finds, scored at 06:49.** E017 falls from 252 to 169 on another finder's ground, so the third condition needs 211.

| Right of 304 | Own ground | Another finder's | Unseen grounds | Grey |
| --- | ---: | ---: | ---: | ---: |
| E017, photograph | 252 | 169 | 174 | 214 |
| Long run, photograph | 245 | 215 | 211 | 241 |
| Long run, skull alone | 241 | 241 | 243 | 243 |
| Long run, both together | 248 | **239** | 242 | 243 |
| Short run, photograph | 227 | 180 | 177 | 208 |
| Short run, skull alone | 208 | 214 | 212 | 210 |
| Short run, both together | 228 | 212 | 210 | 211 |

The long run was scored at 08:20 and meets the third condition with 239, still with the naming step that pasted pictures taught. The skull alone is what frees an answer from the ground. The short run reaches that without any find of fox, badger or stone marten.

**Pasted pictures hurt the last step.** In the short run the naming step gets 19 of the 46 scarce finds without them and 14 with them, for the photograph and for both together, and the mean moves
by less than half a point. The strength of the correction hardly matters there.
Without them the short run names 186 of the 339 instead of 189 and the others get 0.822 instead of 0.824, so little is lost.

The same holds for the long run, learned again at 08:00 without pasted pictures. Both together then has a mean of 0.832 and names 15 of 46 instead of 5. On exactly the 44 finds that the rule
was written for it names 13 instead of 4, one short of the 14 it needs, since the two others show one stoat that came later. **The rule stays, so this run still fails.** From here on no pasted picture teaches the
naming step.

**Two short runs, written before either started.** Both repeat the 2,000 steps without finds of fox, badger and stone marten and change one thing, so 189 of 339 and 0.824 are the numbers to beat.

- **Shared.** Skulls on a new ground are a kind of their own, whoever photographed them, and compete with each other. It is kept if at least 206 of the 339 are right and the others do not lose more
  than half a point.
- **Broken.** One skull in five that is laid on a new ground first loses an end or a few pieces, up to 45% of what is seen, and is then not cropped. 54 were looked at and pass. It is kept if the mean
  over all species rises by half a point from 0.775 and at least 180 of the 339 are right.

What is kept goes into the next long run with another random order, free-b, which is averaged with the first one and judged by the same three conditions on the same 44 finds.

**Neither is kept, scored at 11:50 on 26 December.** Both together, with and without pasted pictures in the naming step:

| | Right of 339 | Others | Mean over all | Scarce, of 46 |
| --- | ---: | ---: | ---: | ---: |
| Short run | 189, 186 | 0.824, 0.822 | 0.775, 0.771 | 14, 19 |
| Shared | 156, 147 | 0.827, 0.819 | 0.769, 0.760 | 14, 17 |
| Broken | 183, 184 | 0.826, 0.818 | 0.775, 0.768 | 14, 16 |

Letting museum skulls and finds compete on new grounds makes it worse, so the missing comparison was not the reason. free-b therefore changes only the random order.

**Looked at again.** The 21 finds of stoat, weasel and polecat are clear photographs. In five a hand gives the size away. Small skulls are photographed from very near, so the near end
looks too large, which no museum photograph shows.

**One model to cut the skull out, and more looks, written before the trial started at 12:05.** The vote of three models is too heavy for the owner's computer.

- The tested finds are cut by BiRefNet dynamic alone and by BiRefNet lite alone and named by the first long run, both ways of looking together. Dynamic is taken if its mean is at most half a point below that
  of the vote. Otherwise dynamic and general cut together. Lite is only reported, since the owner prefers a precise cut to a quick one.
- The finds are also described mirrored, turned by a quarter and upside down. The mean of the photograph and its mirror, or of all four, is taken if it gains at least half a point and no
  fewer finds are right.
- The locked photographs are cut in the same job and nothing more.

**Dynamic alone is as good, 26 December at 15:30.** The first long run names the 2,135 tested finds, both ways of looking together.

| Skull cut out by | Mean | Finds right |
| --- | ---: | ---: |
| The vote | 0.8315 | 1,840 |
| BiRefNet dynamic | 0.8315 | 1,837 |
| BiRefNet lite | 0.8277 | 1,828 |

The identifier uses dynamic. The mirrored picture beside the photograph gives 0.8325 and all four ways of turning it 0.8331, which is far from the half point asked for, so neither is used.

**The naming step has nothing left to give, 26 December.** On the vectors of the first long run, both ways of looking together, eleven changes were tried on free processors. Counting
American kin as the European name, such as wapiti as red deer and American hares as hare, gives 0.823 for a base of 0.832. Taking out the directions in which finds and museum photographs differ,
other weights between the two ways of looking, other shares of finds and other strengths all land between 0.828 and 0.835. Moving museum vectors onto finds, by their middle alone or by their spread too, gives 0.830 and 0.829 there, and 188 and 159 instead of 186 of the 339 finds in the run without their kind. Adding the answers of E017 gives 1,847 right instead of 1,838. The encoder decides.

**What both models get wrong.** 202 of 2,133 finds are missed by E017 and by the long run. 96 random ones were looked at. About a third are fragments or badly broken. About a third
could be told by size, from a finger, a hand or a shoe beside them. About ten look wrongly named by their finders. The rest are clear pictures of fox and dog, fox and raccoon dog, hare and rabbit, or two
martens, where finer detail should help.

**Sharper pictures were planned at 12:50 and dropped at 13:05, before anything ran.** E017 at 336 pixels, scored on all 2,133 finds for the first time, names 1,826 against 1,821 at 224 and its mean is lower. Its
earlier gain came from 972 of them. A sense of size does not help either. Untuned vectors guess the length of skulls from families they never saw with an error of 30%, and put weasel, stoat, mink, marten,
otter and badger in the right order, but added to the answers this gains nothing at any weight.

**What still tells finds from museum photographs, 26 December.** The skull alone on grey, described by the first long run, is told apart as find or museum photograph in 99.6% of pairs, in genera that the
test never saw. So the ground is gone and the source is not. It lies in the colour. Measured on the bone of 1,000 teachers:

| Median | Finds | Museum | Pairs told apart by it alone |
| --- | ---: | ---: | ---: |
| Saturation | 0.15 | 0.48 | 93% |
| Red minus blue | 0.07 | 0.31 | 93% |
| Long side of the crop, pixels | 672 | 322 | 92% |

Naturalis photographed under yellow light, and it is where the stoats, weasels and polecats come from. It has one mink. So yellow means stoat and grey means mink, which costs nothing to learn. Up to now the colour of a
museum skull moved towards that of finds in only 40% of the draws, and only part of the way. Fifteen simple measurements tell the two kinds apart in 98% of pairs. With equal white balance and tones it is
still 97%, and 87% once the colour is gone.

**Grey pictures, written at 13:15 before any of these runs started.** Every photograph becomes grey, and the darkest and brightest tones on the skull are the same for all, while the encoder learns and before every answer. While it learns,
the mix of the colours, the tones and the number of pixels vary. 96 pictures were looked at, half of them from museums, and I could not tell which.

- *gap-grey* repeats the 2,000 steps without finds of fox, badger and stone marten. Colour is the reason, at least in part, if 206 of the 339 are right instead of 186.
- *grey* repeats the long run of 6,000 steps. It is judged by the three conditions, both ways of looking together and no pasted pictures in the naming step. It takes the place of the first long run
  if it also meets them where that one failed.
- *arms-2* waits for Kaggle's TPU, whose 20 free hours a week are unused. One process drives its eight chips, since the machine refused one process for each. It repeats both runs with other random orders, lets skulls on new
  grounds compete whoever photographed them, now that they look alike, and tries twice the steps, 24 tuned blocks and a higher learning rate. The variant with the highest mean that meets the conditions is taken, and all are reported.
- The choice among them is made on the 2,135 development finds, so their numbers will be a little too good. The locked test stays closed until one setting is frozen.

**The long grey run meets all three conditions, scored at 19:28 on 26 December.** Both ways of looking together, no pasted pictures in the naming step.

| 2,135 spent finds | Mean | Right | Scarce, of the same 44 | Another finder's ground, of 304 |
| --- | ---: | ---: | ---: | ---: |
| E017, on 2,133 of them | 0.809 | 1,821 | 7 | 169 |
| First long run, in colour | **0.832** | **1,840** | 13 | 239 |
| Long run in grey | 0.815 | 1,815 | **17** | 239 |

Taking the colour out costs the common species 1.6 points and gives four more scarce finds. The gain is polecat, 5 of 8. Stoat and weasel stay at 1 of 13, so colour was not their only trouble.

**The pair, written at 19:30 on 26 December, before its ground test and before either final training started.** The two runs fail on different finds. 1,730 are right in both, 110 only in colour, 85
only in grey. The plain middle of their similarities has the best mean so far, 0.839 with 1,860 right, but only 13 of the 44, because the colour model pulls them to mink again.

- Colour may therefore judge only between names that finders photograph often. The twelve names with fewer than 60 finds among the teachers get the similarity of the grey model alone. The others get the
  middle of both, after the colour model is shifted so that its best common name is level with that of the grey one. 60 is the limit that the pasting has used since 25 December, and nothing else was tried but
  the same rule for the five scarce names alone, which gives 0.834.
- This was thought of after seeing that the plain pair lost the scarce finds, on the same finds that judge it. It scores 0.835, 1,851 right and 17 of 44. Only the locked test can say whether it holds.
- *ground-a* describes the pictures of the ground test with the first long run once more, this time keeping the vectors. The pair is frozen if it names at least 211 of the 304 on another finder's ground.
  Otherwise the grey model is frozen alone.
  It was cut off at 1:31 on 27 December by the six hours it had been given, before anything was named. It now runs on a graphics card, and *ground-other* describes the 304 deciding pictures
  alone on a processor. Whichever comes back first is judged by the same rule.
- *grey-final* and *colour-final* repeat the two long runs with the development finds as teachers, 3.4 GPU hours each of the 14 left.
- The locked test is opened once. The pair or the grey model, whichever is frozen, is compared with E017. The other one and the colour model are named in the same go and reported, and they change nothing.
- An arm of arms-2 that comes back before the freeze replaces the grey half only if the pair gains a full point of the mean with it and keeps 14 of 44.

**Colour is not the main reason, the short grey run says at 20:13 on 26 December.** Without finds of fox, badger and stone marten among the teachers, grey pictures name 197 of their 339 finds. In colour it was
186, and 206 were asked for, so the rule is missed.

| Both ways of looking, no pasted pictures | Fox, of 188 | Badger, of 122 | Stone marten, of 29 | Others |
| --- | ---: | ---: | ---: | ---: |
| In colour | 98 | 88 | 0 | 0.822 |
| In grey | 98 | 99 | 0 | 0.794 |
| With their finds, long run in grey | 169 | 110 | 9 | |

- What is lost goes to the nearest relative that finders do photograph. Foxes become raccoon dogs (44) and dogs (38), stone martens become pine martens (22 of 29).
- So museum skulls alone teach the model a species that stands apart, such as the badger, and fail where a close relative has finds. That is the case of stoat and weasel beside the mink. The ground, the colour and the
  competition between kinds were each part of it, and with all three removed the gap is still there. Finds of the species itself close it.
- The grey half stays in the pair for what it was judged on, the three conditions, and not for this reason.

**The pair passes the ground test and is frozen, 2:40 on 27 December.** It names 243 of the 304 finds on another finder's ground, and 211 were asked for. No arm of arms-2 came back in time.

| Right of 304 | Their own ground | Another finder's | One no teacher lies on | Plain grey |
| --- | ---: | ---: | ---: | ---: |
| E017 | 252 | 169 | | 214 |
| Colour half | 253 | 239 | 241 | 243 |
| Grey half | 246 | 239 | 238 | 244 |
| **Pair** | **256** | **243** | 241 | **247** |

- The [table](../../results/E018/grounds-pair.csv) has every answer. frozen.json holds the pair with both final trainings and, only to be reported, each half alone.
- Both encoders run on the owner's Mac. Six development photographs each give the same vectors there as on Kaggle, with cosines from 0.995 to 1. Copies with weights of eight bits fall to 0.97 and are not used.

## Which model cuts out the skull, 25 December

The owner asked for the most precise cut-outs before anything trains on them. Seven setups drew the same pictures. 88 have an exact outline, since they are museum skulls from green
cloth laid on the grounds of finds, and there the colour alone tells bone from cloth. 96 are real finds, judged by eye with the models in a hidden order.

| Model | Outline within two pixels | Thin bone kept | Finds cut wrong, of 96 | Seconds on a T4 |
| --- | ---: | ---: | ---: | ---: |
| **Vote of the three marked \*** | **93.9%** | 87.4% | **2** | 2.0 |
| BiRefNet general \* | 93.5% | 87.4% | 5 | 0.4 |
| BiRefNet dynamic, 1536 pixels | 93.1% | 89.2% | 4 | 0.6 |
| BiRefNet dynamic, 1024 pixels \* | 92.9% | 88.6% | 4 | 0.3 |
| BiRefNet lite, chosen at first | 92.5% | 88.2% | 10 | 0.2 |
| SAM 2.1 on what Grounding DINO finds for "an animal skull" \* | 89.3% | 80.3% | 1 | 1.4 |

- **On clear pictures all are close. On finds they fail on different photographs.** BiRefNet keeps a glove or loses a snout now and then. SAM nearly always picks the right thing and
  draws it less sharply. The middle answer of the three for every pixel fails twice, on fur that hangs on the skull and on an antler.
- An outline teaches only when at least two models overlap with the vote by 0.9. That leaves out the antler.
- The vote was judged knowing which it was, on the 24 finds where any model had failed or come close. The other 72 were good in every model.
- **SAM is only asked where the two BiRefNets overlap by less than 0.95**, 15 of 120 photographs. That catches every failure above but the fur, changes the
  known outlines by less than half a point and saves over half of the time. The first 1,600 photographs got the full vote on processors.
- **The first 1,491 real outlines hold up.** The rule for teaching accepts 1,423 of them. Of 100 random accepted finds none is cut wrong, one keeps a strip of ruler and one a
  shadow. What it rejects are knives, lighters, boots, loose jaws and blurred edges. [Verdicts](outlines-looked.csv)
- **The second round holds up too.** It added 2,062 outlines on processors, 1,958 of them believed. 96 random cut-outs from museums and 96 from finds were judged by eye.
  None is cut wrong. Ten keep something small besides the skull, such as a museum string, a grass stalk or, once, the stick that a skull was hung on.
- **The last round finished on graphics cards.** 19,709 outlines took 2.1 GPU hours, 0.85 seconds a photograph. Half precision finds the same boxes and masks on six
  photographs per card, so it was used. 23,358 photographs now have an outline. In this round 91% of the listed finds that teach and 97% of the listed museum skulls are
  believed. Of 192 more random cut-outs none is cut wrong and 17 have a small flaw. In all rounds that is 0 of 484 cut wrong.
- **The scarce museum skulls are pasted again with the voted outlines.** 1,750 skulls of twelve species gave 5,250 pictures on 1,910 grounds in five minutes on processors.
  96 random ones were judged by eye. Every skull is whole. About a third show patches where the finder's own skull was taken away.
  That cannot teach the encoder a species, since free.py lays finds and museum skulls of every species on such grounds in 30 and 40% of their views. The pasted
  pictures only enter the naming step, with trust 0.3. Whether patches pull common species towards scarce names there has to be measured with and without them.
- Cropping of the teaching views, measured on 2,700 draws from 900 skulls: 52% keep nearly the whole skull, the others about three quarters, and 1.3%
  less than half. The identifier's own two close-ups keep a median of 71%, so the encoder practises what it will be shown. E017 learned with the
  same shares. Tuning without cut views has not been tried.
- [Scores](../../results/E018/outlines.csv) · [Verdicts](outlines-judged.csv) · segment18.py makes and scores the pictures.

## Are the names of the teachers right, 25 December

Finders were split into five groups and each group was named by the untrained encoder after learning from the others. 86% of 12,100 finds get their own name. Only 42 get another
one with a share above 90% and less than 3% for their own, 15 of them fox and dog. Wrong names are rare, so nothing was removed.

## Locked before training

New finds by people who appear in no earlier set, of every listed species where they exist, and every scarce skull that can be found from sources that
never taught. Nobody in them teaches. Museum skulls and web pictures are reported apart from finds.

Locked on 24 December at 21:06, before any model had named one of them. Photographs, with skulls in brackets:

| Species | Finds | Collections that never taught |
| --- | ---: | ---: |
| Stoat | 5 (2) | 19 (11) |
| Weasel | 2 (2) | 7 (5) |
| Polecat | 4 (2) | 18 (12) |
| Pine marten | 7 (7) | 12 (7) |
| Stone marten | 13 (6) | 7 (5) |
| Red squirrel | 2 (2) | 12 (7) |
| Mole | 2 (2) | 23 (17) |
| Hedgehog | 5 (3) | 14 (11) |
| Bats, three species | 0 | 12 (10) |
| Other names | 235 (169) | 272 (168) |
| **All** | **275 (195)** | **396 (253)** |

385 strangers of 291 skulls are locked beside them. The scarce species are pooled as one figure for finds and one for collections, because no single
species has enough skulls. That figure and the mean over all species decide what is claimed.

## Confirmation, once

E017 as shipped and the new model name every locked photograph. Every species and view, two photographs of one skull, strangers and the owner's
skulls are reported.

**Opened once, at 2:54 on 27 December.** The pair is much better on skulls from collections that never taught and no better on finds.

| Mean over species, and photographs right | E017 | Pair | Won and lost | Colour alone | Grey alone |
| --- | ---: | ---: | ---: | ---: | ---: |
| Finds, 275 | 0.832, 218 | 0.819, 215 | 19 and 22, p 0.76 | 0.839, 216 | 0.808, 207 |
| Collections, 396 | 0.773, 302 | **0.857, 332** | 47 and 17, p 0.0002 | 0.833, 329 | 0.840, 327 |
| Scarce species among the finds, 27 | 12 | 15 | 6 and 3, p 0.51 | | |
| Scarce species in collections, 117 | 81 | **92** | 17 and 6, p 0.035 | | |
| Two photographs, 99 pairs of finds | **89** | 83 | | 87 | 81 |
| Two photographs, 196 pairs in collections | 147 | **173** | | 175 | 172 |
| Strangers refused, of 385 | **278** | 250 | | 255 | 240 |
| Listed animals turned away, of 671 | 96 | **52** | | 50 | 66 |

- **Claimed.** Skulls from new collections, on average over species 86% against 77%. Scarce species there 92 of 117 against 81. Nothing is claimed for finds. The gain there lies between -7.9 and +5.2 points, and
  on the 2,133 development finds the pair was 1.4 points ahead with 1,850 right against 1,821.
- Stoat goes from 0 to 13 of 24 over both parts, and the four mustelids among the finds from 3 to 9 of 18. Weasel falls from 7 to 4 of 9.
- **Size is not what was lost.** The lost finds looked like a pattern, hares called rabbits, roe deer called red deer and otters called mink, as if E017 had read the size from the ground. The development finds
  say otherwise. Names of another size are given 158 times by E017 and 156 times by the pair, and hares are called rabbits 25 and 16 times. The pattern was chance.
- Adding E017 as a third voice gives 1,862 right in development with a third of the say, 0.5 points more in the mean. That is not worth a third encoder.
- The owner's skulls are named on the owner's Mac when it is free. The locked sets are spent and count as development from now on.

**Which model becomes the default, written at 3:38 on 27 December before the owner's skulls were named.** The pair does, unless it names at least three fewer of the owner's skulls than E017, whose 13 listed
skulls give 29 of 39 over the three single sides. The reasons are 2,065 right against 2,039 on the 2,408 finds of development and test together, 332 against 302 of 396 on new collections, and 243 against
169 of 304 on another finder's ground. Against it speak 83 instead of 89 of 99 pairs of finds, 250 instead of 278 of 385 strangers refused and about 40 instead of 12 seconds for a photograph. E017 stays available as the quick one.

**The pair is the default, 4:19 on 27 December.** It names 32 of the 39 single photographs of the owner's skulls. With their lengths it is 34 against 37 for E017.

## Machines and budget

No money. Free Kaggle hours only, 7 GPU hours until 26 December 01:00 and 30 a week after that. Heavy work runs there, since the Mac is shared.
