# E019 · Research audit

**The biggest gains need no training. Knowing where a skull was found and how long it is would lift the old names on a list of 97 from 75 to about 87%, which is what the photograph alone reaches on today's 33.** The length in that test
was made up by the computer, so real ones come next. For the picture itself the best leads are close-ups of the teeth, a second kind of encoder and rendered 3D skulls. Nothing we read shows a fault in the way we work.

[Every source](../../results/E019/sources.csv) · [Mistakes](../../results/E019/mistakes.csv) · [Place and length](../../results/E019/evidence.csv) · [Stopping at genus](../../results/E019/ranks.csv) · [Script](mistakes.py) · [Scope](audit.md)

Written on 28 December 2026. 81 sources, 47 of them from 2026. For 40 we worked from the full text and for about 20 from the abstract. The rest are pages, registers, search summaries or our own counts. The column `read` says which.

## Why we are wrong today

All 284 wrong answers on 2,135 finds were looked at, mixed with 120 right ones and first without knowing which was which. The longer list has every name with 30 or more teaching photographs.

| What the wrong answers have in common | 33 names | 101 names |
| --- | ---: | ---: |
| Wrong answers | 284 of 2,135 | 648 of 2,472 |
| The right name was second or third | 231 | 435 |
| The two animals differ in size by a quarter or more | 191 | 318 |
| The given name was never recorded within 1,500 km | 68 | 265 |
| Neither size nor place would tell | 60 | 187 |
| The name at the source looks wrong, or the picture shows no skull | about 16 | not judged |

- **Broken skulls are not the main problem.** 49% of the wrong answers show a broken, hidden or cut off skull, and so do 40% of the right ones. If broken skulls were as easy as whole ones, about 40 mistakes would go.
- **More finds still help.** 30% of answers are wrong for species with fewer than 60 finds, 19% up to 300 and 10% above. A study of fossil shark teeth levels off at 200 to 500 pictures.
- **The test has faults of its own.** Among the surest mistakes are what looks like a hedgehog filed as cat and a muskrat filed as brown rat, and two pelvises slipped through as skulls. New tests need a check of the name by eye.
- **What is left for the bone alone** are pairs such as stone and pine marten, raccoon dog and fox, red and grey squirrel, sheep and goat.

## What place and length could give

Finds with a known place. The place is one rough rule without any tuning. Lengths are drawn from a table of typical lengths, and those of new names are guessed from body weight, so the last three rows are hopeful.

| What the tool knows | 33 names, old | 97 names, old | 97 names, new | 97 names, among three |
| --- | ---: | ---: | ---: | ---: |
| Photograph alone | 87% | 75% | 66% | 92% |
| with the place | 89% | 82% | 71% | 96% |
| with a rough length | 90% | 79% | 71% | 95% |
| with a ruler | 92% | 81% | 73% | 96% |
| with place and ruler | 94% | 87% | 78% | 98% |

**Family is nearly always right,** 94% on 101 names and 95% with the place. With the place known, a tool that aims at nine right answers in ten and otherwise says genus or family would name a species for 79% of finds, and be right on 89% of those.
SpeciesNet by Google names one for 83% and is right on 94.5%.

## A general AI does as well as our pair

The rival apps publish no score, and the one that names its engine sends the photograph to a general AI. So we tried one. A fresh Claude Opus 5.6 without access to anything else named 90 development finds, three of each of 30 species from different finders, choosing among our 33 names. [Every answer](../../results/E019/rival.csv)

| Of 90 finds | Our pair | General AI |
| --- | ---: | ---: |
| Right | 67 | 67 |
| Right among three | 85 | 80 |
| Right family | 87 | 85 |
| Species with under 60 teaching finds, 27 | 14 | 12 |

- **They fail on different skulls.** Each is right alone on 10. Where both agree, 57 of 64 are right, and one of them is right on 77 of 90.
- **Joining them is not solved.** One rule fixed before looking, our name when they agree or ours is at least 90% sure and otherwise the name of the AI, gives 69.
- **What it does not show.** 90 finds cannot see a difference under about ten points. Our settings were chosen on these finds, which favours us. The AI was given the 33 names and took ten minutes, most sheets twice, which no app does. It may have met some of the photographs when it was trained. It saw no place and no length, and neither did ours.

## What the research says

| Part | What we learned | What it changes |
| --- | --- | --- |
| 1. Skulls and bones | The only published score on bones found by the public is 21% of species and 38% of families, over all bones and with standard networks. On skulls alone our pair names 70% among 279 species. Most studio studies reach about 90%. A study of moles rose from 91 to 97% with close pictures of teeth and ear bones, and genus before species | Test a close look at the teeth |
| 2. Many species, few photographs | Light tuning protects rare names. Common names should not be cut down. Pictures made by AI help only with the bad ones sorted out | No made-up pictures. Small added weights become an arm of the next training |
| 3. Museum to phone | Dutch fossils show our own result. On pictures by the public a model taught by museums is right for 23%, by the public 57%, by both 57%. Moths show that museum pictures do help names without finds | Use museums to add names, not to repair names that have finds |
| 4. 3D and made pictures | Renderings took a studio test from 85 to 95%. Variety of light and angle matters more than realism | Test on six species with hidden finds, as planned |
| 5. Place, size, several photographs | Soft maps beat hard borders. A study of insects adds size the way we do, and it helps most with few pictures. More sides of a skull help, and most of it comes by the third | Keep our length step, add place in the same way |
| 6. Being unsure | Answers that mix species and family can keep a promise about how often they are right, and people prefer them. Close relatives of listed animals are the hardest strangers | Stop at genus or family. Teach the refusal with relatives |
| 7. A better eye | DINO encoders beat BioCLIP 2 on fine differences in two studies, one of them with sharper pictures, and BioCLIP 2 wins on average when nothing is tuned. Joining a second encoder is usually better than asking a language model. Weights mixed from before and after tuning carry over better | Test a DINO encoder as a third eye and mixed weights |
| 8. Small and fast | A network of 50 million weights reached its teacher after learning from BioCLIP 2. We use 1,260 million. One study found the teaching itself added little | Teach a small one and compare it with the same one taught plainly |
| 9. More photographs | See below | Names from papers, depth from finds |

## Where more photographs are

- **Finds we left out ourselves.** We stopped at 600 records per species outside the old list. GBIF has about 5,800 more marked white-tailed deer, 4,400 raccoons, 2,000 opossums and 1,500 mule deer.
- **Skulls in scientific papers.** 1,062 open figures name 928 living mammals, and 767 of those are new to our models. Experts named them, and 420 captions give a scale or a length. They are museum pictures, and most species have only one or two.
- **Unmarked records.** 92,381 American records were sorted as dead animals by another team and never seen by us. 26 of 430 random ones show a skull, so about 3,800 to 8,000 in all. Most are raccoon, deer and opossum, so they add little breadth.
- **Not worth it.** Records marked dead without the bone mark show a skull on 1 of 288 first photographs.
- **No ready set to download.** The register of research data has 466 entries for skull pictures and no large named set among them. Small ones are 538 Asian squirrels, 356 files of shrews and moles, and scans of apes, monkeys and lemurs from the Smithsonian.
- **AnimalClue adds no pictures.** We list 3,042 of its 4,568 bone records, and most of the other mammals are the raccoons, deer and opossums counted above. About 513 skull records of its own test part are among our finds.
- **Lengths for new names.** A table of 2022 with 404 species was found in the open archive of PubMed Central, which also holds the attachments of papers. Where it has no length, body weight gives one to about 12% within an order.

## The ideas, ranked

The most an idea can win is counted on the mistakes above. What we expect and the hours on free graphics cards are judgements, not measurements.

| | Idea | At most, 33 names | At most, 101 names | We expect | Hours | What speaks against it |
| --- | --- | ---: | ---: | --- | ---: | --- |
| 1 | Place, and genus or family when unsure | 68 of 284 | 265 of 648 | 2 points on 33 names, 5 to 7 on 101 | 0 | Imported skulls and pets. Needs a place from the user |
| 2 | Length from a ruler or coin | 191 of 284, 234 with small differences | 318 of 648, 471 | 2 to 5 points | 0 | Young animals, dogs and broken snouts. Few people measure. With insects the strongest network gained almost nothing from size |
| 3 | Rendered 3D skulls | names with under 60 finds, 35 of 284 | 68 of 648 | large for names without finds, none for common ones | 6 to 8 | Pasted museum skulls failed in E018. Only shown inside one studio |
| 4 | A better eye: teeth, a DINO encoder, mixed weights | 231 of 284 | 435 of 648 | 1 to 2 points | 1 to 6 | Sharper pictures gave 5 of 2,133 in E018. A third encoder is slower |
| 5 | One small model taught by the large ones | none, it is for speed | none | under a second for the encoder on this Mac, 1 to 3 points lost | 6 to 10 | Rare names may suffer most when a model shrinks |

A stand-in for idea 4 was tried on stored answers. An untuned encoder that is right for only 763 of 972 finds still lifts the pair from 841 to between 845 and 851.

**These five go on to a test, cheapest first.** Each ends when its result is below the line.

| | Cheapest test | Ends if |
| --- | --- | --- |
| 1 | Counts from GBIF per region with a floor, chosen on half of the finders and tried on the other half and on regions left out | old names gain less than 1 point on the short list or new names less than 3 on the long one |
| 2 | Measure at least 60 finds with a ruler, coin or hand in the picture | less than half of the gain of the made-up lengths is left |
| 3 | Hide the finds of fox, coyote, skunk, bobcat, black bear and mink, teach with renderings | less than a quarter of the lost finds come back beyond museum photographs |
| 4 | Mixed weights are out, E017 had tried them. A close look at the teeth, 1 to 2 hours. Then DINO untuned as a third eye, 1 to 2 hours. Tune one only if it wins | less than half a point for mixed weights, less than one point for the others |
| 5 | A small network taught by the pair on 40,000 finds, beside the same one taught plainly | more than 3 points behind the pair |

**A sixth joined on the same day.** A general AI is the rival in every later test, with the same place and length as ours, and a partner to try. In a broader study joining a second encoder was usually better, and the one language model that won cost 300 times as much. It would also send the photograph to a paid service, so it can never be the only way to an answer.

**These wait, with the reason.**

- **More schooling on unnamed bone pictures.** It gained up to 10 points in new places with 340,000 pictures, on six of the largest graphics cards. We have about 110,000 pictures and one free card.
- **Small added weights instead of tuning 12 blocks.** Three studies favour them for rare names and new places. It becomes an arm of the next training, not a test of its own.
- **A border around every species against strangers.** First see how many strangers the longer list turns into names.
- **Pictures made by AI.** Bones would be drawn wrong and nobody would notice.
- **Guessing size from the picture alone.** Did nothing in E018, and is about half right for fish.

## What this audit does not show

- Most studies test one studio, one group of animals or insects and plants. Gains for skulls found by the public are our guess until tested.
- We searched mostly in English. Reading ended when a third round of searches brought evidence but no new idea. One close study, AnimalClue, was missed by all three rounds and only turned up in our own old notes, so others may be missing too.
- The rough place rule knows only where others photographed bones, not where animals live.

**For the owner.** These papers would help most and could not be read by a program or are paid.

- [Moths with BioCLIP 2.5](https://doi.org/10.1038/s41598-026-75760-1), free to read in a browser. It uses our encoder on our problem. Which way of tuning and which picture changes helped most?
- [DINOv2 from pressed plants to the field](https://doi.org/10.1007/s00521-025-11499-6), paid.

The owner brought two others the same day, on insect size and on schooling without names, and accepted the licence of DINOv3. The timm library offers it without a form.
