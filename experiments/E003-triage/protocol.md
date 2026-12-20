# E003 frozen protocol

Question: can simple rules release proposed crops without accepting unsafe
examples? Compare assisted visual review before scaling. This is a one-time
development validation, never a sealed species test. Freeze this note, panel
selection and rules in Git before acquiring or seeing the fresh images.

## Design

- E002 warm cropper at 85da5ed. On E002 the pixel rule accepted five unsafe
  views with ink or suspected ink and lost four usable views. The conservative
  rule accepted zero unsafe views and lost ten useful ones. Tune here only.
- Sample one pair per species per collection for ten species listed in panel.py.
  Choose lowest SHA-256 of E003: plus catalogue number after excluding either
  URL seen in the prior cache or earlier exploratory Naturalis sheets. Lock
  the resulting catalogue and URL sequence with selection.sha256. No replacements.
  Check exact image duplicates. This does not resolve historical specimens
  catalogued twice. Never infer archive prevalence from this small panel.
- Budget 40 URLs, 8 MB maximum per photo, no cloud, no training or bulk jobs.
  Use original photos locally. Do not send images to an external model.
- Pixel rule rejects missing or narrow proposals (<180 px), foreground fraction
  outside [0.32,0.65], centre below 0.60, bright corner above 0.40, or peak dark
  stroke density above 0.55. See gate.py for exact definitions. Proxies can
  confuse ink with sutures, jaws with crania and cards with bone.
- Conservative rule also holds every lat view. The suffix is a routing hint
  from metadata, never a model input. Include unfiltered proposals as a control.
- Assisted review: inspect numbered crop panels without seeing the rule outputs
  or source sheets. Accept only plausible sufficiently intact crania with no
  visible or suspected writing, label, barcode, serious clipping or obstruction.
  Reject obvious wrong material or damage. Route uncertainty and potential ink
  to hold. Record first-pass calls before examining originals. A hold counts as
  a rejection for immediate yield. Also score a hybrid accepting conservative
  passes and manually reviewing every other returned proposal.
- Second pass: compare against originals and inspect native crops for ambiguous
  details. Use this review as a provisional reference. Require the available
  cranium and visible upper teeth retained, adequate detail, no major damage,
  no label or code fragments and no suspected identifiers. Attached jaws and
  plain grid lines are allowed. Record all applicable hazards (card, ink,
  jaw-only, other). Missing proposals have no usable crop. Log salvageable
  source failures separately. Same reviewer, no independent expert truth.
- Ink is not grounds to discard a specimen. Split apparent accession marks
  from possible marks and taxonomic words. Count otherwise useful ink-only
  crops and clean partners. Report an optimistic ceiling if all ink-only cases
  could be cleared safely. Do not assume a number is harmless or erase anatomy.
  Mark salvage candidates only when the affected region could plausibly be
  excluded without losing teeth or key anatomy. Never release marked originals.
- Report unsafe acceptances among accepted crops and among unsafe proposals,
  useful single views lost among reference-usable crops, at least one useful
  accepted view per specimen, complete pairs and review workload. Count each
  hazard separately. If no examples occur, report the hazard as untested.
  Any unsafe acceptance rules out unattended use. Even a clean small panel
  only warrants further validation. No tuning after opening the fresh sample.
