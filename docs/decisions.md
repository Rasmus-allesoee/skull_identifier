# Decisions

**D001 · Global collection discovery, mammal-first validation** — [E001](../experiments/E001-global-audit.md).
The paired source includes both European and non-European mammals. Retain all
candidate metadata and choose validation targets by independent evidence.
Revisit when another group has stronger paired or field data.

**D002 · Local metadata and selective image caching** — E001 suggests roughly
50 GB for one source at its large delivery size. Cache the small source archive
and stream selected files into reviewed crops. Revisit external storage if
re-fetching or preserving raw material becomes costly. No cloud deployment.

**D003 · Tooling follows the work.** Python 3.12, Make and a pinned development
environment cover the audit. Keep heavyweight model dependencies out of this
environment. Revisit a platform-aware lock such as Pixi when Apple Silicon and
Linux training requirements are known.

**D004 · Review views individually, split by specimen** — [E002](../experiments/E002-crops/README.md).
Keep clean single views eligible even if their partner is unusable. Group both
in one split. Require visual review for now because colour cropping can select
an identification card or leave writing on bone. Revisit after independent
screening for residual identifiers and non-cranial material.

**D005 · Hold the marked view and preserve its clean partner** — [E003](../experiments/E003-triage/README.md).
Keep visual review for all proposals. Store numeric marks separately from
taxonomic text and preserve possible salvage cases. Require independent checks
of masked derivatives and new jaw-only examples before relaxing review.

**D006 · Retain manually masked candidates for review only** — [E004](../experiments/E004-masks/README.md).
Keep a separate lossless derivative and mask linked to the source specimen.
Count additional angles separately from new specimens. Require independent
anatomical review and a check for mask-based shortcuts before training use.
Retain compact detached jaws in rejection tests.

**D007 · Use frozen DINOv2-S/14 and cosine class prototypes as the reference**
— [E006](../experiments/E006-baseline/README.md). Preserve the development
folds and compare against training majority and background on the same groups.
Prioritize more individuals per collection and independent photographic styles.
Revisit the encoder when alternatives can be compared on matched samples.

**D008 · Keep original palatal crops as the reference input** —
[E008](../experiments/E008-background/README.md). U²-NetP replacement
lost accuracy at matched depth. Retain the silhouettes for paired research.
Require replication on fresh specimens before promoting the exploratory
combination. Reconsider higher resolution segmentation when hardware permits.

**D009 · Carry original plus silhouette as a challenger** —
[E009](../experiments/E009-replication/README.md). The fresh two-example
test improved in both directions. Keep D008's original RGB reference.
Reconsider the default after testing other views and photographic styles,
with particular attention to the repeated whiskered bat regression.

**D010 · Preserve view identity and accept single views** —
[E010](../experiments/E010-views/README.md). Use separate palatal and lateral
references for known views. Preserve palatal RGB as the common comparison.
Revisit a second-view requirement only with gains over both single views
across independent styles, relevant relatives and varied jaw positions.

**D011 · Judge progress outside Naturalis and distrust single-backdrop classes** —
[E011](../experiments/E011-independent/README.md). Use the 51 independent skulls
as the main development comparison beside any Naturalis score. Keep RGB as the
reference, since the silhouette lost both slender squirrels it had right. Report
a skull-on-black arm next to it. Fox recall inside Naturalis is not evidence of
fox anatomy. Revisit once each label has references from several photographic styles.

**D012 · Build on BioCLIP 2 with style suppression** —
[E012](../experiments/E012-transfer/README.md). It is the challenger to beat in every new
comparison, on both the RGB crop and skull-on-black. Keep DINOv2-S RGB as the fixed yardstick
until a setting also recovers slender squirrels. Do not scale DINOv2 further. Add references
from a new source only when the source covers several species, and always test with that
source left in as well as out. Revisit when size is an input or balanced second-style
references exist.

**D013 · Use RGB with real finds of every likely species as references** —
[E013](../experiments/E013-size-finders/README.md). Replaces D007, D008 and D012 as the
reference: BioCLIP 2 on the RGB crop, style learned from real photographs and renderings, and
Naturalis, museums and finds counted equally. Skull-on-black and the silhouette are dropped.
Never add finds of one species without finds of the animals it is confused with. Aim for five
to eight finds per species. Length stays optional and off. Keep DINOv2-S in the same recipe as
the small-model candidate for phones. Revisit after a locked confirmation on new finders.

**D014 · Thirty northern species with close-ups, borrowed worlds and optional length** —
[E014](../experiments/E014-thirty/README.md). Extends D013 and is the reference to beat, confirmed at
67% of species and 88% of families on unseen finds. The encoder sees the whole skull and a
close-up of each end. A species without museum skulls gets an estimated museum style. Length is
optional, and a missing one changes nothing. Show the two or three best species, since the right one is
among the first two in 90%. Do not claim that unknown mammals are recognised. Collect more finds per
species before a larger encoder or fine-tuning. Revisit the small model once references are deeper.

**D015 · Deep references with a small trained layer** —
[E015](../experiments/E015-depth/README.md). Extends D014 and is the reference to beat, confirmed at 79% of
species and 92% of families on unseen finds. The layer starts from the species averages and is pulled
back to them, so it pays where a species has 30 or more finds. Keep adding finds, since
doubling them still gains two to three points. Similarity stays the refusal rule, and "another mammal" built from
known outside species is the challenger, to be judged on fresh strangers. iNaturalist has almost no more
palates of stoat, weasel, polecat, martens and red squirrel, so those need other views or museums.
Do not claim a gain for careful studio photographs. Revisit when other views join or the encoder is tuned.

**D016 · One model for every side, and ask for a second photograph** —
[E016](../experiments/E016-views/README.md). Extends D015 and replaces D010's separate references per view. It is the
reference to beat, confirmed on unseen finds at 81% of species from below, 74% from above and 61% from the
side over the thirty shared names. Keep one average per species and side in one shared space, and never ask the user for the
view. Average the similarities of several photographs. The product should ask for a second photograph from another side, since that
gains about ten points. Finds count for half of every average, the pull towards it follows the number of
photographs, and dogs, foxes and raccoon dogs get a second layer. Moose, cattle and horse are names. Goat stays off until
it no longer costs sheep. "Another mammal" replaces low similarity as the refusal, without any claim that strangers are safely
recognised. Revisit when BioCLIP 2 is tuned or the side views of mustelids are deeper.

**D017 · Tune the encoder without paid cloud** — the owner declined Google Cloud on 23 December 2026, since those
credits belong to another project. Offers were read on that day and change often.

- **Kaggle is the first choice.** It gives [30 GPU hours a week](https://www.kaggle.com/docs/efficient-gpu-usage), runs of
  [up to 12 hours](https://www.kaggle.com/docs/notebooks) and two T4 cards that
  [count as one hour](https://www.kaggle.com/product-feedback/361104). Two T4 have about the listed half-precision speed of the L4 behind
  the 20 hour estimate, so one week may be enough. That is arithmetic from data sheets, not a measurement.
- **The training copy is private and stays.** The owner approved the reference photographs for training and wants anything of later
  use kept on Kaggle while storage is free. Keep every dataset and run private, never publish them, and delete only what is no longer needed. The owner's
  own skulls stay local as a private test.
- **Processor hours are unlimited there.** Bulk downloads from iNaturalist, sorting and cropping run on Kaggle too. `python -m skullbench.cloud` starts a
  run, follows it and fetches the result. At most two graphics runs may wait at a time, and a queue of ten to twenty minutes is normal.
- **Modal is the reserve.** It has [$30 of free compute a month](https://modal.com/pricing), but it needs a payment card and may interrupt a GPU job.
- **Not usable or not certain.** SageMaker Studio Lab is closed to new customers, free Colab promises no GPU, Lightning AI does not state how many free
  hours it gives, and neither AWS nor Azure says whether trial credit covers GPU machines.
- **The new Mac joins in January 2027.** It keeps every photograph local and has no weekly limit. We found no published training speed for
  its chip on a model like ours, so measure it on the same subset then.
- **More cloud may come.** The owner expects a subscription with ten dollars of Google credit a month. Ask before using any of it.

Measured on 23 December 2026 with half of the blocks tuned at 224 pixels, one T4 trains on 49 photographs a second for BioCLIP 2 and 20 for BioCLIP 2.5.
E017 fitted into one week of free hours. Revisit when the new Mac is here.

**D018 · Name skulls with BioCLIP 2.5 tuned on finds** — [E017](../experiments/E017-tuning/README.md). Extends D016 and is the reference to beat,
confirmed on fresh finds at 88% of species from below, 92% from above and 82% from the side, families 93%. The last 12 blocks learn species, genus and family from 30,205
photographs. The naming step, one average per species and side with a small layer, stays as it was. Photographs nobody judged one by one may teach
once a random sample of their source passes, and never score. A setting that costs time or data needs a gain of one point, so 336 pixels stay
out. "Another mammal" may now be described as refusing about four in five strangers, not as a safe guard. Do not claim that finds of
stoat, weasel, polecat, pine marten, red squirrel or bats are recognised. Hundreds of museum skulls of the first three did not change that. Revisit when a way is found
to make them carry over, or when a phone needs a smaller model.

**D019 · Two models that cannot lean on the background answer together** — [E018](../experiments/E018-scarce/README.md). Extends D018 and is the new default. A colour and a
grey encoder look at the photograph and at the skull cut out of it, and the colour one has no say about the twelve names that finders hardly photographed. It is confirmed on skulls from new
collections at 86% of species against 77% for E017. On finds it is level with E017, 215 against 218 of 275, so no gain may be claimed there. It was chosen because it is ahead on all
finds together, 2,065 against 2,039 of 2,408, and because another background costs it 13 of 304 finds where it costs E017 83. Every skull that teaches gets a new ground most of the times it is drawn, a
photograph competes only with species that its own kind of picture holds, and pasted pictures never teach the naming step. The price is about 40 seconds a photograph on the Intel Mac, where E017 takes 12, and fewer strangers refused, 65 against 72%.
E017 stays as `--model runs/models/north-33-tuned.npz`. Museum skulls alone do not teach finds of a species whose relative finders photograph often, so do not collect more of
them for that. Revisit when finds of small mustelids exist, or when one model can do the work of both.

**D020 · Breadth counts as much as accuracy** — asked for by the owner on 28 December 2026. The list of 33 northern names came from E014 and was never meant to stay. The encoders of E018 already learned 680 species and
the tool keeps quiet about 647 of them. A species joins the list when enough teachers from different people exist and unseen photographs show what it costs its relatives, not because it lives in Denmark. Hard species
such as stoat, weasel and polecat get their share of the work and no more. Report accuracy on the old list, on the new names and over all of them, so that neither goal hides the other. Mammals come first. Birds and other classes follow once the owner is satisfied with them.

**D021 · A general AI is a yardstick, not a reason to stop** — [E019](../experiments/E019-breadth/research.md#a-general-ai-does-as-well-as-our-pair). On 90 development finds a general AI that was given our 33 names was right 67 times, as often as the pair of E018. Many finders use one, so every milestone test also
asks a general AI, blind, on the same photographs and with the same place and length. The owner said on 28 December 2026 that the tool keeps its value even when it is beaten, since it is free, private and runs on the finder's own computer, where a language model is costly and heavy. Do not claim to be better than what people can already
use until a locked test shows it.

**D022 · A place opens the world list** — [E019](../experiments/E019-breadth/protocol.md). Told where a skull was found, the tool chooses among 834 mammals, weighs each by sightings and bone finds nearby and says species, genus or family as far as it is sure. Without a place it keeps to the northern 33 names, since the long list alone costs the
old ones 15 points. A country is enough. An impossible species still counts 3% of the likeliest one, because skulls are bought and carried home. The table ships with the model and nothing is sent anywhere. Lengths expect the errors people make, broken skulls among them. Species with fewer than ten teaching photographs are often wrong, so depth for
those comes before more names.

**D023 · 3D skulls teach names that lack finds, and the tag NoAI does not keep them out** — [E019](../experiments/E019-breadth/protocol.md). Renderings of five scanned foxes brought back 25 of 90 lost fox finds, and did slight harm once real finds had taught. So scans go to thin and new names first, with close relatives
photographed alike, and whether they help rich names is asked once in a training of the encoders. The owner decided on 28 December 2026 that Sketchfab's models marked NoAI may teach. The site's terms define the mark as a ban on programs that generate new content, and ours only names skulls. A maker who turns down machine learning in
their own words is still left alone, no model is passed on or published, and the owner's own scans stay a private test.
