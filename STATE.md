# State · 20 December 2026

**E002 complete.** Local development only. No training, uploads, cloud work,
sealed evaluation or live jobs. Website unchanged.

- [E001](experiments/E001-global-audit.md) identified 10,676 candidate Naturalis
  catalogue pairs. [Source inventory](datasets/README.md) tracks wider leads.
- [E002](experiments/E002-crops/README.md) screened 24 deliberately selected
  pairs. The warm cropper yielded 24 usable views, 17 specimens with a usable
  palatal view and seven with both views. This is a development estimate only.
- Review runs/E002/examples.png, grid0–3.png and warm/review0–3.png locally.
  Keep all 24 specimens in development. Source sheets, unchecked crops and
  review panels must stay out of training. See D004 in docs/decisions.md.
- Biggest hazards are accession ink on bone, labels near anatomy, outright
  selection of a species card, and jaw-only records. Some views are misoriented.
  Taxonomy, independence and field transfer still need validation.

## Next prompt

Start E003. Compare conservative rejection of label cards, ink and isolated
jaws with assisted manual review. Use E002 for development and freeze the
rules before checking a fresh sample across both collections. Measure unsafe
acceptances and useful single views lost. Keep it local and do not train on
review sheets or scale bulk downloads.
