# Lessons

Keep only findings that change how we work. Revise when stronger evidence arrives.

- **Look for the provider archive before counting records.** GBIF institution
  facets missed Naturalis and paging repeated records. The provider archive
  let us join media rights and views directly. [E001](../experiments/E001-global-audit.md)
- **Score anatomy and leakage separately.** An accurate crop can preserve an
  accession number on bone. Review each view individually and keep the specimen
  together when splitting. Seven of 24 pairs passed both views, while 17 had
  at least one usable view. [E002](../experiments/E002-crops/README.md)
- **Measure what rejection costs in specimens as well as views.** Rejecting
  both views when one had ink would have lost seven clean partners in E003.
  A palatal-only rule avoided marked crops but still passed damaged material.
  Test leakage and anatomical failure separately. [E003](../experiments/E003-triage/README.md)
- **Check the edges of a mask and the shape of the negative controls.**
  A tight mask can leave ink even with zero overlap on protected areas.
  Compact detached squirrel jaws passed the same filter that rejected open
  V-shaped jaws. [E004](../experiments/E004-masks/README.md)
- **Count affected individuals before adopting a filter.** A symmetry check
  halved false passes on isolated jaw halves while still passing one half
  from every affected specimen. All three new useful losses were from ZMA.
  [E005](../experiments/E005-jaws/README.md)
- **Keep background and collection controls in species comparisons.**
  Corners alone identified 13/36 specimens. Crop macro accuracy on nine shared
  labels fell from 79.6% to 57.4% when training on the opposite collection.
  A gap remained with training depth matched. [E006](../experiments/E006-baseline/README.md)
- **Measure added depth on matched targets.** The second training individual
  improved both transfer directions on average. Adding all available examples
  on the original targets exchanged four correct and four wrong predictions.
  Check which species gain or lose. [E007](../experiments/E007-depth/README.md)
- **Check interior openings and thin bone after removing backgrounds.**
  U²-NetP cleared every sampled corner yet broke arches and retained some
  orbital background. A silhouette can carry useful shape and preparation
  artifacts together. [E008](../experiments/E008-background/README.md)
- **Keep the same possible predictions when target coverage differs.**
  RMNH had no fresh common pipistrelles, yet that species was the most
  frequent wrong answer for both RMNH whiskered bats with fusion.
  Dropping the class would hide the failure. [E009](../experiments/E009-replication/README.md)
- **Check actual pose and jaw position before interpreting side views.**
  Some lateral files showed the palate again. Every retained RMNH whiskered
  bat had separate jaws while each ZMA animal had associated jaws. A view
  effect can also reflect preparation. [E010](../experiments/E010-views/README.md)
- **Tabulate label against backdrop before trusting a class.** All eight fox
  references were on grid paper, and fox recall fell from 100% to 2/10 in other
  museums. The first warning sat in one report and never reached a handoff.
  Known confounds now live on the dataset card. [E011](../experiments/E011-independent/README.md)
- **Check the photograph against the name, even from a museum.** Two of 48
  Smithsonian squirrel and fox records showed another animal. Dentition and the
  image title exposed them. The aggregator's species field did not. A Paris
  long-eared bat from Brazil proved to be another genus, found only after scoring.
  Check locality against range before the freeze.
  [E011](../experiments/E011-independent/README.md)
- **Test with a new source left in, not only out.** Finder references that were nearly all
  foxes looked harmless with the source held out, then turned every other finder skull into a
  fox when they stayed in. [E012](../experiments/E012-transfer/README.md)
- **Ask whether species or source decides similarity before buying a bigger model.** In DINOv2
  two species from one museum were more alike than one species from two museums, and larger
  versions did not fix it. An encoder trained on species did.
  [E012](../experiments/E012-transfer/README.md)
- **A confirmation set must contain the confusable species.** 20 plantain squirrels alone could
  not show that a setting called every small Asian squirrel plantain.
  [E012](../experiments/E012-transfer/README.md)
- **Rehearse a single-use test on skulls with known answers.** Running the confirmation code on
  the development panel first showed it reproduced every score before the one real run.
  [E012](../experiments/E012-transfer/README.md)
- **A test of one species cannot tell recognition from bias.** E012 found 27 of 29 finder foxes
  with a recipe that also called half of the finder martens foxes. No other animal was in the
  test. Include every likely mistake, and count false alarms. [E013](../experiments/E013-size-finders/README.md)
- **Matching photographs beat more technique.** Four to eight finds per species gained more than
  the encoder, the mask or skull length did. Cover all competing species in the same photographic
  style, or the covered ones absorb the rest. [E013](../experiments/E013-size-finders/README.md)
- **Report a chosen setting next to its nested score.** The best of 27 settings scored 82%. Choosing
  on one half and testing on the other gave 71%. [E013](../experiments/E013-size-finders/README.md)
- **Try the licences and small museums skipped earlier before calling a species unavailable.**
  Weasels went from one skull to twelve in an afternoon. [E013](../experiments/E013-size-finders/README.md)
- **Every added species taxes the old ones.** Going from ten to thirty names cost finder foxes 22 of 84.
  Rescore the old species on every expansion and report both. [E014](../experiments/E014-thirty/README.md)
- **A species seen in only one world attracts photographs from that world.** Dog had finds but no
  museum skulls and collected foxes. Estimating the missing style removed a third of that.
  [E014](../experiments/E014-thirty/README.md)
- **Look closer before looking for a bigger model.** Two close-ups of the same photograph gained more
  on the small encoder than rotations did, and carried over to the large one.
  [E014](../experiments/E014-thirty/README.md)
- **Pilot an expensive idea on the small encoder.** Six variants took a quarter of an hour on DINOv2-S and
  picked the one worth twenty minutes on BioCLIP 2. [E014](../experiments/E014-thirty/README.md)
- **Judge a side input again when the competitors change.** Length added little among ten species and
  passed its rule once weasel, stoat and polecat competed. [E014](../experiments/E014-thirty/README.md)
- **Assert freshness in code, not by care.** The freeze script refused a skull whose finder sat on the
  right side but whose upload was too old. [E014](../experiments/E014-thirty/README.md)
- **More finds help the average and can still hurt one species.** Foxes went from 60 to 39 of 84 when their
  rivals dog and raccoon dog grew from 8 finds to 95 and 32. Read every species beside the mean.
  [E015](../experiments/E015-depth/README.md)
- **A model that ranks thumbnails makes review cheap.** Trained on earlier picks and blind to species, it put
  usable views first, so 2,320 crops were judged instead of 24,834 photographs. It also hides what looks
  unlike the earlier picks. [E015](../experiments/E015-depth/README.md)
- **Unmarked records are a poor source.** 18,706 of them held 39 skulls and ten usable palates.
  [E015](../experiments/E015-depth/README.md)
- **Known neighbours are caught, unknown ones much less in development.** An outside class caught 46% of
  species it had been taught and 33% of genera it had not. [E015](../experiments/E015-depth/README.md)
- **Give a measurement and the shipped code the same sign and the same path.** A margin meant opposite
  things in the two until they were compared. Check that both give identical scores before a
  single-use test. [E015](../experiments/E015-depth/README.md)
- **Test an assumed limit before building around it.** We wrote that only photographs from below work. The E015 model had
  never seen another side and still named 67% of species from above. [E016](../experiments/E016-views/README.md)
- **A second photograph beats a better model.** Two views of one skull gained ten points on unseen finds, more than any change of
  encoder, layer or data in this round. [E016](../experiments/E016-views/README.md)
- **Eight museum skulls can outvote 200 finds.** When worlds count equally, eight foxes on grid paper pulled the fox average away from
  what finders send. Look at how much each source weighs, not only at how many skulls it has. [E016](../experiments/E016-views/README.md)
- **Let a class move as far as its data allows.** One strength for all species held foxes back and let scarce species drift. A
  pull that weakens with the number of photographs helped both. [E016](../experiments/E016-views/README.md)
- **Keep an arm without the repair in the confirmation.** It showed that the fox repairs brought foxes back to where E015 was, and
  no further, which the headline alone would have hidden. [E016](../experiments/E016-views/README.md)
- **Draw candidates in hash order once a model says they are likely.** Taking the best first had filled earlier sets with easy
  pictures. [E016](../experiments/E016-views/README.md)
- **Rebuild an old score with new shared code before trusting it.** The comparison with E015 exposed ten museum skulls that one version
  used and the other did not. [E016](../experiments/E016-views/README.md)
- **Look at random crops of every source before anything learns.** Two long training runs saw museum cards with the species name on
  them. Nothing in the scores gave it away, looking at the crops did. [E017](../experiments/E017-tuning/README.md)
- **Different finders can post the same skull.** Ten people had photographed one dog skull on a campus. Keeping finders apart was
  not enough, so finds of one genus within two kilometres are now compared by place. [E017](../experiments/E017-tuning/README.md)
- **Do not judge a run by its interim check.** Training without museum photographs looked two to four points behind twice and
  ended 0.8 points ahead on the real scoring. [E017](../experiments/E017-tuning/README.md)
- **Photographs nobody checked only pay once the encoder learns too.** They cost every frozen encoder but one up to three points,
  while the tuned one reached 84.5% with them against 81.5% in a short run without. [E017](../experiments/E017-tuning/README.md)
- **Showing a scarce species more often does not replace more skulls.** The encoder had memorised the few it was given, and
  drawing them more often lost a point. [E017](../experiments/E017-tuning/README.md)
- **Read robots.txt before the first request.** Five photographs had been fetched from a museum server that asks AI agents to stay away.
  The same files lay on Wikimedia Commons, which allows it with a contact address and waiting times. [E017](../experiments/E017-tuning/README.md)
- **Measure what the background is worth before the first long run.** Lay the same skull on another ground and count. Two experiments went by before anybody
  did, and the model had been getting a third of its answers from the ground. [E018](../experiments/E018-scarce/README.md)
- **A scarce class loses because its rivals are common in the same kind of picture.** Every finder's mink taught that finds are not stoats. Let a photograph compete only with
  classes that its own kind of picture holds. [E018](../experiments/E018-scarce/README.md)
- **Two kinds of picture may never compete when one of them is missing for a class.** Then nothing teaches the difference between a museum polecat and a finder's mink. Only finds of
  the class close that gap. [E018](../experiments/E018-scarce/README.md)
- **A shortcut that is easy to measure need not be the reason.** Colour told finds from museum skulls in 93% of pairs, and taking it out gave back 11 of 339 finds. Run the short test before telling the story. [E018](../experiments/E018-scarce/README.md)
- **Check a pattern in the errors on the larger set.** 41 changed answers looked like a lost sense of size, and 2,133 finds showed no trace of it. [E018](../experiments/E018-scarce/README.md)
- **Two models with different blind spots can share the work.** Give the one that is misled no say about the classes where it is misled. [E018](../experiments/E018-scarce/README.md)
- **Pasted pictures may teach the encoder and should not teach the naming step.** Leaving them out there gave nine more scarce finds. [E018](../experiments/E018-scarce/README.md)
- **Compare outline models before anything is trained on their outlines.** The quick one cut 10 of 96 finds wrong and the best 2. Faults in a test's own pictures also
  looked like faults of the model. [E018](../experiments/E018-scarce/README.md)
- **A gain on part of the finds can vanish on all.** Sharper pictures gained on 972 finds and gave five more on 2,133. [E018](../experiments/E018-scarce/README.md)
- **A test of 275 cannot see a gain of one point.** Say before opening it how large a gain it can show, and keep collections apart from finds. [E018](../experiments/E018-scarce/README.md)
- **Read the rules of the site that holds the pictures before asking anyone to sign up.** The records of Artportalen are open to programs, its pictures are not. [E018](../experiments/E018-scarce/README.md)
- **Compare the wrong answers with right ones before naming a cause.** Half of the mistakes show a broken skull, which sounded like the reason until 40% of the right answers did too. [E019](../experiments/E019-breadth/research.md)
- **Count what a cause holds before paying for a cure.** Two thirds of the mistakes are between animals of clearly different size, which no encoder has to solve. [E019](../experiments/E019-breadth/research.md)
- **Ask in slices.** GBIF hands out a long list quickly by month and hardly at all by page 100. [E019](../experiments/E019-breadth/protocol.md)
- **People have already measured.** The text beside a record often holds the length of the skull, wrong in the way users are wrong. That made a better test than any simulation. [E019](../experiments/E019-breadth/protocol.md)
- **Look for what was left out before collecting more.** 7,820 good crops lay unused because of a cap and a test design. [E019](../experiments/E019-breadth/protocol.md)
- **Try the rival before praising the project.** No app published a score, which looked like an empty field until a general AI tied with our best model on 90 finds. [E019](../experiments/E019-breadth/research.md)
- **Read the project's own notes before searching outside.** The closest published test was named on our source register since E001 and three rounds of searching missed it. [E019](../experiments/E019-breadth/research.md)
- **Judge a sample before a big download.** Records marked dead looked like 160,000 leads and held 1 skull in 288. [E019](../experiments/E019-breadth/research.md)
- **Give a slow job twice the time you think it needs.** One was cut off at two thirds after six hours. [E018](../experiments/E018-scarce/README.md)
- **Look at what the encoder gets, not only at the raw pictures.** The renderings were judged good, but the step after them cut nothing out and the next job had already begun. A job that makes pictures should stop itself when its outlines cannot be used. [E019](../experiments/E019-breadth/protocol.md)
- **Test on whole photographs that nobody filtered.** Every earlier test used crops that the finder of skulls had got right, so its faults never showed in a score. Where two ways of finding the skull fail differently, looking at both beats choosing one. [E019](../experiments/E019-breadth/protocol.md)
