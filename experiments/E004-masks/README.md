# E004 · Masking localized accession numbers

21 December 2026 · [Protocol](protocol.md) · [Mask measurements](../../results/E004/mask_metrics.csv) · [Pair accounting](../../results/E004/recovery.csv) · [Jaw check](../../results/E004/gate.csv)

**Keep six masked views as development candidates pending independent review.**
Five hand-drawn polygons passed initially. Revising one boundary brought the
total to six. No visible tooth, silhouette or other obvious landmark was lost
under the final masks at native resolution. Small areas of bone surface were
necessarily obscured. This does not establish that the hidden texture or a
learned response to the patch is harmless.

## Yield

The baseline is E003's second visual pass, not the first-pass screening
decisions. Use one derivative per view and count the same catalogue only once.

| Policy | Accepted views including candidates | Specimens | Complete pairs | Added pairs |
| --- | ---: | ---: | ---: | ---: |
| Clean reference | 20 | 15 | 5 | 0 |
| Bounding rectangles | 24 | 15 | 9 | 4 |
| First polygons | 25 | 15 | 10 | 5 |
| Reviewed polygons | 26 | 15 | 11 | 6 |

Every marked view already had a clean partner. **Added specimens = 0** for
all three methods. The number of independently cleared training views added
is also zero. This is a feasibility study on deliberately promising cases,
not an archive-wide recovery estimate.

## What was measured

I located the inscriptions manually in E003's original native-resolution RGB
crops. Each [polygon](regions.json) conceals the whole number in one flat gray
patch, including the spaces between digits. No inpainting or anatomical detail
was synthesized. The same polygon's enclosing rectangle is a simpler comparator.
The first protected region is a filled dental region where visible, except on
15l, a dorsal view without visible teeth. Other regions are three-pixel lines
marking nearby contours and landmarks. These are local checks, not exhaustive
anatomical segmentations. I reviewed the original, polygon and box windows
at 1:1, with additional magnification for boundary checks. See [visual calls](ratings.csv).

- 07l, 15l and 20l are vault or braincase views. 12l, 13l and 14l carry
  numbers on the associated mandible. The rectangles on 12l and 14l overlapped
  protected regions by 903 and 77 pixels respectively. The other four passed.
- A small dark remnant remained near the upper boundary on 12l. This failed
  the first polygon despite zero overlap with the protected areas. I extended
  that side and tightened the lower boundary. Treat the revision as manual
  rework. It is the closest case to the lower jaw edge and merits a second opinion.
- Reviewed masks occupied 0.66–2.26% of their full crops, including background.
  They covered 21,921 pixels in total versus 34,603 for the six rectangles
  (36.6% fewer). No reviewed mask crossed an annotated zone even after a
  two-pixel square dilation in a post-hoc sensitivity check. All pixels outside
  each mask were identical after saving and decoding the lossless derivative.
- Four unmarked E002 controls received translated, sometimes mirrored masks
  on copies only. These covered ordinary surface texture and colour, with no
  obvious tooth or contour loss. Placement was anatomy-guided. They cannot
  reveal what ink originally concealed. The six actual E003 palatal partners
  remained unmodified and all passed the frozen filter.
- A conspicuous patch can encode species, angle or collection. Avoid giving
  masked material privileged status. Future evaluation needs held-out clean
  specimens, matched sham occlusions and independent review before promotion.

## Separate jaw-only challenge

Hand-drawn windows on cached source sheets simulate wrong crop proposals.
Coordinates in [jaws.json](jaws.json) and [extra.json](extra.json) map from
480 × 360 to native pixels. No review montage was used as input. The original
E003 gate ran unchanged. The results are conditional on these windows.

| Panel | Pixel rule passed | Conservative rule passed |
| --- | ---: | ---: |
| Clean palatal partners | 6/6 | 6/6 |
| Detached jaws from palatal sheets | 2/9 | 2/9 |
| Exploratory extra jaw crops from lateral sheets | 2/6 | 0/6 |

For jaw-only inputs a pass is a **false acceptance**. The first challenge
covered eight E003 records. Seven open V-shaped jaw arrangements were rejected.
Both compact halves from 07p passed, including one with an accession number.
They belong to the same squirrel. After seeing this failure I added six
E002 lateral-sheet controls from separate records. The pixel rule passed
07l and 10l, also squirrels. The conservative rule held every lateral image
by suffix alone. This is no evidence of improved jaw recognition. Do not pool
the follow-up into the original panel or use any jaw controls in recovery counts.

## Offline replay

Requires the existing E002 and E003 caches and manifests at the repository root.
No network, training, model weights, additional acquisition or cloud compute.
The scripts verify the E003 source digest, reconstruct source crops, check
37 input files for changes and bind the local inputs to inputs.sha256.

```sh
D=experiments/E004-masks
.venv/bin/python "$D/audit.py"
.venv/bin/python "$D/recovery.py"
.venv/bin/python "$D/panels.py"
```

Compare runs/E004 CSVs to results/E004. Local outputs include native.png
(first pass), reviewed.png (revision), controls.png, jaws.png and extra.png.
Binary masks accompany the full-size derivatives. Keep every derivative,
control and source tied to its original development specimen. Never train
on the panels. The same reviewer placed and evaluated the masks.
