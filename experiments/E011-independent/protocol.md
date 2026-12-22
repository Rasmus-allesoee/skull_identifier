# E011 · Acquisition and review

Can the ten E009 labels be tested on skulls photographed outside Naturalis?

## Limits set before any request

- **Leads.** Start from cached E001 pages. Cached USNM rodents were a sample
  and the cached iNaturalist projects favour North America, so allow one
  metadata probe by exact species. At most 80 requests, 1.5 s apart, cached.
  GBIF preserved specimens with still images, excluding Naturalis, and
  iNaturalist research-grade observations annotated as bone.
- **Rights.** Media-level CC0 or CC BY only, checked per photograph.
- **Thumbnails.** Added after the metadata probe, before any image request.
  Most records outside USNM do not name the view. Triage at most 600 thumbnails
  (about 300 px, 40 MB together), one worker per host. Include skull
  or cranium preparations with open media, MNHN records without a stated
  preparation, and at most 60 field observations per species in salted order.
- **Photographs.** At most 160 files, 12 MB each and 500 MB together, one at
  a time, 1 s apart. No refills after seeing results. Local cache only.
- **Compute.** Existing DINOv2-S/14 and U²-NetP weights, two CPU threads,
  ten minutes. No cloud, fine-tuning or outreach.

## Review, before any embedding

- Take the species from the record's own taxon, never the search term. Reject
  a museum record whose image titles name another species.
- One photograph per physical record, palate showing, cropped by hand or to the
  largest bright object on black. Long side at least 200 px. Hold visible species
  text, missing palates and side-dominant poses. Mark `hard` for oblique,
  cut-off, obstructed or heavily broken skulls, but keep them.
- When a museum host refuses automated access, use at most the 300 px GBIF copy
  already held from triage. Do not retry another route.
- Of 32 valid plantain squirrels take 12 by salted record hash. The other 20
  stay unscored for a later test.

## Frozen comparison

Lock 52 skulls (`groups.sha256`). Reference bank: all 106 Naturalis palates
from E006 to E009, 8–12 per label (`datasets/naturalis-palatal-v1.sha256`).
Every query competes against all ten labels, including the labels with no
target. Cosine prototypes, no fitting on targets.

1. **Arms.** RGB reference against RGB + silhouette (E008 equal concatenation).
2. **Primary panels at full depth.** Collections: mean recall over the four
   labels with at least two targets (plantain, slender and red squirrel, fox).
   Field: fox recall. Other labels are listed one by one, never averaged.
3. **Controls.** Leave-one-out on the bank for the same labels gives the
   within-Naturalis level. Field skulls that are not foxes show whether
   natural ground alone is called fox.
4. **Secondary.** Depths 1, 2 and 8 with exact subsets. Correct family. Clear against
   hard. Snout turned left by quarter turns against as photographed.
5. **Decision.** Replace the RGB reference only if the challenger gains in both
   primary panels and loses on no label with five or more targets. Otherwise
   keep D008. Orientation can change capture advice only if it gains in the field
   panel for the RGB reference.

One fox label dominates the field panel. This measures transfer for that
species and exposes failures. It cannot estimate field accuracy across species.
These skulls become development data once scored.
