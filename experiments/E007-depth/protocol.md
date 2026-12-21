# E007 · Frozen before scoring

Does a second training individual per species improve opposite-collection
identification? Keep E006 development images and controls fixed. Select a
maximum of 34 previously unreviewed pal files, 8 MB each, one request at a
time, no retries or substitutions. Never use review sheets or ink. Review
native crops and allow rectangular recrops. Permit minor damage or ties if
tooth rows and basicranium remain interpretable. Hold major obstruction,
severe damage and unclear views. One group per distinct specimen after review.
The pilot selection and expanded group hashes bind ordered records and crops.
Use at most 56 new DINOv2 passes, two CPU threads and ten minutes per run.

## Primary

All ten labels, all 64 groups. Each target has only opposite-collection
training candidates. Use exactly one then two distinct individuals per label.
Average over every combination uniformly and independently across labels,
using identical sets for crop, corners and majority. For a query, enumerate
per-label prototype scores and compute exact winner frequencies by multiplying
the fractions of competing draws beaten, breaking ties alphabetically.
All classes tie under matched majority. Average correctness first by label,
then equally across labels and target collections. Also report specimen mean,
per-direction class errors and confusion. No seed, tuning or probability
calibration. These are averages over training choices on fixed development data.

## Diagnostics

- Repeat at 1, 2 and 3 for the eight labels with at least three individuals
  in each collection. Do not compare absolute levels across label sets.
- Use all available training groups on the ten-label panel. Compare before
  and after adding training groups on the original E006 transfer targets only,
  holding the same nine labels and 33 targets throughout.
- Treat a positive crop gain in both directions exceeding the mean background
  gain as support for further balanced sampling. Otherwise prioritize a paired
  shortcut experiment. Do not infer field performance from either outcome.
