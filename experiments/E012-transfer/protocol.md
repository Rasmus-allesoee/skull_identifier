# E012 · What closes the gap outside Naturalis?

Written before any new encoder, reference mix or confirmation skull was scored.

## Levers

1. **Encoder.** Frozen, same letterboxed crop, summary token, cosine prototypes.

   | Name | Weights | Size | Licence |
   | --- | --- | ---: | --- |
   | DINOv2-S/14, reference | held since E006 | 89 MB | Apache 2.0 |
   | DINOv2-B/14 | [export](https://huggingface.co/onnx-community/dinov2-base/tree/31ef06cac16d5d301c5930d147002a058c85a5e4) of facebook/dinov2-base | 347 MB | Apache 2.0 |
   | DINOv2-L/14 | [export](https://huggingface.co/onnx-community/dinov2-large/tree/4b3550c593d51ac1a870d48d411f35eff4eaf353) of facebook/dinov2-large | 1,218 MB | Apache 2.0 |
   | BioCLIP 2 image tower, ViT-L/14 | [export](https://huggingface.co/LocalNaturalist/bioclip2-onnx-fp32-with-inat-embeddings/tree/aa27fbc25eff1aca7cf210f1fdfba0df8f50873d) of imageomics/bioclip-2 | 1,218 MB | MIT |

   Sampled tensors from the first, last and non-block layers of each export match
   the official files. SHA-256 pins are in src/skullid/encoders.py. DINOv3 is left
   out because its own licence needs the owner's acceptance.
2. **Reference styles.** Add E011 skulls to the 106 Naturalis references, always
   leaving out the whole source of the skull being tested. Sources are Smithsonian
   (25 skulls), iNaturalist (22) and four small museums taken together (4 foxes).

Each runs on the RGB crop and on skull-on-black, with the same input for references
and queries.

## What the second lever can and cannot show

- Open palates in a second style exist only for foxes and squirrels. Side, top and
  front views dominate elsewhere. Commons offers four more palates, two of them foxes.
- Leaving out the Smithsonian leaves plantain and slender squirrels with Naturalis
  references only. For them the test can show harm, not benefit.
- **Same-source ceiling.** Leave out only the tested skull and keep its source. This
  shows what references in the right style would be worth. It is not a transfer result.
- **Synthetic styles.** Render every reference on grey, white, green and brown noise
  with modest light and colour changes, then average. This treats all ten species
  alike, so it cannot tie a style to a species. Try on the smaller encoders first.

## Exposure

BioCLIP 2 learned from [TreeOfLife-200M](https://huggingface.co/datasets/imageomics/TreeOfLife-200M),
which includes a GBIF snapshot of 1 May 2024 with species labels. It may have seen our
museum skulls and older finder skulls. Finder observations created on or after that
date cannot be in it. Report foxes before and after it separately, and treat any
Smithsonian gain with BioCLIP 2 as possibly inflated. DINOv2 used no species labels.

## Development comparison

The 51 E011 skulls against all ten labels, every reference used (skullbench.evaluate).
One, two and eight references per label as a secondary view.

- **A.** Mean recall over plantain, slender and red squirrel and fox in museums (29).
- **B.** Recall on finder foxes (17).
- **Guards.** (1) At most one more non-fox called fox than the reference. (2) No label
  with five or more targets in a panel loses more than one skull. (3) Leave-one-out
  macro recall inside Naturalis falls by at most five points.
- **Choice.** Among settings that are no worse than the reference on A and on B and pass
  the guards, take the highest mean of A and B. Within one point prefer the smaller
  encoder, then RGB. If none qualifies, freeze nothing and leave the reserve unscored.

Every species is reported. With this few skulls the winner's development score is
optimistic, which is why the confirmation exists.

## Confirmation, once

- **Skulls.** The 20 reserved Smithsonian plantain squirrels, and finder foxes from the
  102 unscored observations minus those by an observer already in the panel. Same photo
  and review rules as E011, chosen and cropped without any model output, then locked.
- **References.** As frozen, leaving out Smithsonian for squirrels and iNaturalist
  for foxes if the change adds references.
- **Confirmed if** the change beats the DINOv2-S RGB reference in a one-sided exact
  paired test over all confirmation skulls (p < 0.05), neither species gets worse, and
  at most one squirrel is called a fox. For BioCLIP 2 the fox gain must also hold on
  observations created after the snapshot.
- No second attempt on these skulls. They become development data afterwards.

## Limits

Local CPU only, about 45 minutes of encoding in total. At most 400 more thumbnails and
80 photographs (12 MB each), one worker per host. No fine-tuning, outreach or cloud.

## Amendment 1

Written after scoring DINOv2-S and B, before DINOv2-L, BioCLIP 2, any synthetic arm or any
confirmation skull was scored. It makes the rule stricter and adds one lever.

- **Why.** With a skull's own source among the references, all 19 Smithsonian squirrels
  become plantain squirrels and all five finder non-foxes become foxes. Leaving the source
  out hides this, yet it is what users would meet. In DINOv2-S, different species from one
  source are more alike (cosine 0.71) than one species from two sources (0.64).
- **Guard 4, as deployed.** A setting that adds real references must also call at most one
  more non-fox a fox than the reference when only the tested skull itself is left out.
- **Third lever, style suppression.** Use the synthetic renderings as repeated photographs
  of one skull. Pool the scatter between renderings of a skull and between skulls of a
  species, both from Naturalis only, and whiten every embedding with its shrunken inverse
  square root before the same cosine prototypes. Species balanced by construction and no
  outside skull or label is used. Shrinkage is chosen by RMNH to ZMA and ZMA to RMNH macro
  recall inside Naturalis, never on the panel.
- The choice rule and the single confirmation are unchanged. Naturalis leave-one-out for
  this lever refits the whitening without the tested skull.

## Amendment 2

Written after all development scores and before any confirmation skull was encoded.

- **No setting is eligible.** The best ones fail only guard 2. Every BioCLIP 2 setting loses
  both slender squirrels that the reference had right. The rule above says freeze nothing.
- **Exception.** The brief asks for one change to be frozen and confirmed, so we test the
  setting the original rule ranks first among those failing guard 2 alone. That is BioCLIP 2
  with style suppression (shrinkage 0.03), skull-on-black and added references from other
  sources, at 0.787. This is a test, not a promotion. See frozen.json.
- **What the squirrels can show.** On the panel this setting names all 11 plantain squirrels
  correctly and also calls all six slender squirrels plantain. The reserve holds plantain
  squirrels only, so a high score there cannot show that it separates the two.
- **What follows.** If the original confirmation criteria hold, the fox gain is confirmed and
  the setting becomes the challenger to beat. It does not replace the reference while the
  slender squirrel loss stands. If they fail, drop it.
- **Exposure.** Of 49 Smithsonian and other museum skulls in both sets, the public training
  catalogue lists two by GBIF record, both development foxes. No confirmation squirrel is
  listed. The catalogue also holds other providers' copies, so this is strong but not complete.
- After the single run these skulls are development data. Scores of other settings on them
  are exploratory and labelled so.
