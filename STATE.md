# State · 21 December 2026

**E003 complete.** Local research only. No model training, bulk acquisition,
uploads, cloud work or live jobs. Website unchanged.

- [E003](experiments/E003-triage/README.md) froze sampling and rules at eff2181.
  In 20 fresh pairs, assisted review kept 19 of 20 useful views. Conservative
  filtering passed two damaged crops. No new isolated jaws appeared.
- Keep the 20 specimens in development. The second pass is a same-reviewer
  reference. See [lessons](docs/lessons.md) and D005 in docs/decisions.md.
- [E001](experiments/E001-global-audit.md) and [E002](experiments/E002-crops/README.md)
  describe the archive, candidate selection and cropper. The private image
  cache and runs/E003/examples.png are local. Never train on review sheets.

## Next prompt

Start E004. Test whether localized accession numbers can be masked without
losing diagnostic anatomy using E003's six plausible cases. Preserve originals,
compare against clean controls, inspect masks at native resolution and quantify
recovered pairs separately from additional specimens. Include difficult
jaw-only controls as a separate rejection check. Keep it local and small.
