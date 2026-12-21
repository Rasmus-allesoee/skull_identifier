# E008 · Locked paired comparison

Development uses E005 palatal crops 01, 04, 05, 11, 15, 31. Four bats, a
shrew and an otter on a grid. Confirmed no shared normalized catalogues or
photo hashes against E006/E007 and identical pixels to regenerated proposals.
See landmarks.json for sparse manual probes in 400 × 300 display coordinates.
Use these and visual anatomy review only to choose the mask. No species scores.

Select U²-NetP, primary output stretched min to max per image, resized back
to the native rectangle bilinearly and binarized at 128/255. No refinement,
recropping, feathering or removal of components. Input is RGB, Lanczos to
320 square, divided by image max and normalized with ImageNet statistics.
Use original colour on black as primary. Include solid white foreground on
black to isolate mask shape and original colour on mid-grey as sensitivity
check. All feed the same frozen DINOv2 transform including black padding.
Keep original E007 corners and majority controls. Never feed annotations,
sheets or ink derivatives. Invalid or missing inference halts for repair.
Constant or nonfinite predictions become empty masks. Keep all poor masks
and resulting predictions in every paired comparison. No tuning on E007.

Use all 64 fixed E007 groups. Primary is ten-label expected macro recall
with two opposite-collection training individuals per label, averaged equally
over both directions. Use E007 exact subsets and classifier throughout.
Repeat one and all examples plus eight-label depths 1–3 as diagnostics.
Report target differences, class errors and gains/losses. Inspect all masks
against source, record obvious damage and leakage before classification.
Inspect ambiguous cases at native scale. This is a single AI visual audit.
Prefer the new input only if the primary improves in both directions and
anatomical damage does not outweigh the gain. No claim of field performance.

CPU only, two threads, 1 GiB new disk. Stop a model after a completed
pilot image if running mean exceeds 10 seconds or process peak exceeds
3 GiB. One selected model for the full run, 64 masks, 192 embeddings,
ten minutes per stage, no new photos or cloud.
