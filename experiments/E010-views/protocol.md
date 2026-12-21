# E010 · Acquisition and review

Use only the 106 palatal groups locked through E009. Check both views in
the pinned occurrence, the lat and pal captions, rights and unique linkage.
Review 36 existing partners first. Focus on the bat, marten and squirrel
species that can still have pairs in both collections. Skip cells with
two accepted pairs. Take up to four missing partners per other cell by
salted catalogue digest. Only 45 selected URLs, at most 8 MB and 45 s each,
one at a time with 1 s pause. 360 MB maximum. No refills or new specimens.
Allow 1 GiB new disk, two CPU inference threads and ten minutes for up to
55 masks and 110 new embeddings using existing weights. No cloud.

Require side profile with identifiable cranium and visible upper dentition.
Allow oblique sides, strings, broken arches and an associated jaw. Exclude
dorsal or palate-dominant poses, isolated jaws, uncertain or marked bone.
Use native rectangular trims for peripheral labels and separate jaws.
Never use ink derivatives or review sheets. Freeze retained pairs and
feasible panels before scoring. Keep segmentation failures.

## Frozen comparison after visual review

Lock 23 distinct individuals with one palatal and one lateral crop each.
Reuse the E009 palatal feature bank for all earlier groups. These are
development splits, newly partitioned by collection for this question.
Keep one row per physical specimen. Never split the two views.

1. Primary transfer: train on the opposite collection, depth one for all
   four species present in both collections (19 targets). Include all
   available training examples as a secondary result.
2. Depth check: repeat at one and two per species on the same 15 targets
   of the two species with at least two per collection. A bat versus a
   squirrel is an easy binary comparison with no close relatives.
3. Related-species diagnostic: all 23, six labels, hold out one specimen
   at a time, depth one. Training may include the target collection.
   This allows stone marten and slender squirrel to compete. Report pooled
   species recall for this diagnostic. Do not mix it into transfer.

Use E007 exact uniform subsets and cosine prototypes. Every arm faces the
same training individuals, labels and queries within each comparison.
Average hits within truth label then equally over labels, then equally
over target collections for transfer. Compare palate → palate, side → side,
palate → side, side → palate and both → both. Report the cost of changing
query view at fixed training view, and both versus each matched single.
Require both to beat each single view in each primary direction before
preferring paired capture. Check individual gains and losses at full depth.

Frozen DINOv2 RGB is primary. Repeat all comparisons with E008 equal
concatenation of unit RGB and unit silhouette features per view. For both
views concatenate the two unit view vectors in palatal then lateral order
before fitting the usual cosine head. No new weights, orientation fixes,
recropping after review, calibration or model selection on scores.
The jaw field describes the photographed preparation. Attached includes
a jaw held in place by a tie. Never feed that field to either model.
