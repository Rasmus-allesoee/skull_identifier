# Thirty northern mammals v1

**Role.** `north-references-v1` holds references and development skulls. `north-confirmation-v1` was
scored once in E014 and is now spent. `strangers-tuning-v1` set the refusal threshold, `strangers-confirmation-v1` tested it.
**Source.** iNaturalist observations of bone, in the Skulls and Bones project or with "skull" in the
text (344 skulls), Naturalis (87) and Vancouver's Beaty museum through GBIF (7).
**Rights.** 238 noncommercial finds, 65 all rights reserved, 30 CC BY, 5 share-alike or
no-derivatives, 93 CC0 mostly from Naturalis, 7 not stated. The owner approved local nonprofit use.
Never publish or ship the photographs. Credits are in runs/bank.
**Unit.** One photograph from below per physical skull, one skull per observer and species.
**Inclusion.** Rules in the [E014 protocol](../experiments/E014-thirty/protocol.md), all 554 decisions in
review.csv, locks beside this card. Another 87 reviewed finds were never encoded and form a reserve.
**Images.** `skullbench.sets.load(name)` returns records, crops and masks.

## Known confounds

- **Museum skulls exist for only 9 of the 22 new species.** Hare, rabbit, both deer, boar, sheep, cat,
  dog, raccoon dog, grey seal, brown rat, muskrat and beaver rest on finds alone.
- **Backdrop follows size in Naturalis.** Badger, otter and harbour seal lie on blue grid paper, as the
  foxes do. Stoat, polecat, mink, hedgehog, mole and grey squirrel lie on black.
- **Region follows species in finds.** Mink, both seals, grey squirrel and muskrat come mostly from North
  America, the others almost only from Europe.
- Vancouver's stoats and polecats lie on the same green mat as the ten weasels of the
  [fresh set](fresh-palatal.md). They were added so that the mat no longer means weasel.
- Finder labels are often made from these same photographs. 43 of 344 finds are not research grade.
  Hare against rabbit, sheep against goat and brown against black rat are easy to mislabel.
  Two hares with a rabbit-like palate were held.
- Every confirmation find was uploaded after 1 May 2024, after BioCLIP 2's training data. 61 of the
  152 reference finds are older, so the encoder may have seen those.
- Hard means oblique, damaged, dirty, partly hidden or with the jaw attached, 163 of 344 finds.
- Museum lengths exist where a ruler is in view. Grid paper was not measured.
