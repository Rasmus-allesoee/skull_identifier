# E005 · Can bilateral symmetry catch isolated mandibles?

**Drop the extra gate.** It caught one jaw half per affected specimen and
left the other half eligible in all three fresh failures. It also cost three
useful crania. Keep visual crop review and move on to species prediction.

[Locked protocol](protocol.md) · [Per crop](../../results/E005/views.csv) · [Counts](../../results/E005/summary.csv)

## Comparison

The baseline is E003 conservative, including its palatal routing rule. E005
also requires at least 55% reflection overlap in each end quarter at the
best horizontal axis of the whole foreground. The hypothesis was that the
curved incisor or asymmetric rear of a single jaw would break symmetry.
Commit 0157a24 fixed the rule and panel before review. No tuning followed.

| Panel and error | E003 | E005 |
| --- | ---: | ---: |
| Development jaw false passes, crops (specimens) | 2/9 (1/8) | 0/9 (0/8) |
| Required clean palatal controls retained | 6/6 | 6/6 |
| E003 ordinary unsafe passes, views (affected specimens) | 2/20 (2/15) | 2/20 (2/15) |
| E003 useful views lost (specimens losing every useful view) | 7/20 (2/15) | 10/20 (5/15) |
| Fresh single jaw false passes, crops (specimens) | 6/16 (3/8) | 3/16 (3/8) |
| Fresh joined or adjacent jaw false passes | 0/24 | 0/24 |
| Fresh automatic unsafe passes, one proposal per specimen | 6/13 | 4/13 |
| Fresh automatic useful losses, one proposal per specimen | 3/20 | 6/20 |

The six controls are a development subset. E003 lost additional clean views
08p, 10p and 17p under the added rule. Separately, the six E002 lateral
follow-ups were already rejected by routing. Ignoring routing, the pixel
rule passed two of six jaw examples and the added screen passed zero.
The pixel-only columns are diagnostic. E005 was designed for palatal views.

## Fresh review

33 cached Naturalis pal sheets (22 RMNH, 11 ZMA) outside E002/E003.
I visually compared proposals with source previews and inspected ambiguous
details before scoring. [Reference](reference.csv) is a single AI review.
Earlier source previews, catalogue aliases, reshoots and judgment errors
remain possible. These are development data. No archive prevalence claim.

- **Automatic proposals.** E003 passed 23 including six unsafe. E005 passed
  18 including four unsafe. Both rejected the sole jaw proposal (28) and all
  four card cases. The new exclusions were damaged skulls 19 and 21, plus
  usable bat 25, shrew 26 and vertically posed otter 31. The losses fell
  entirely on ZMA. Orientation and partial dentition can hurt reflection.
  Both passed 03 (minor posterior clipping), 07, 08 and 20 (damage).
  Even counting borderline 03 as usable leaves the same difference.
- **Hand-boxed challenge.** 40 native crops from 32 of those specimens.
  Skip 23 due to entanglement. [Boxes](boxes.json) use a 480 × 360 coordinate
  frame. Single means a separately boxed half. Joined includes touching,
  bound or adjacent halves. Peripheral material including a skull tip on 33
  and ink on some jaws limits interpretation. Both gates let through jaws
  from bats 07 and 13 and squirrel 29. E005 still passed 07-1 (0.550),
  13-0 (0.795) and 29-1 (0.591). Do not pool these with automatic proposals.

## Next measurement

A planning count across E002 warm, E003 reference and E005 reference gives
52 distinct candidate palatal catalogues in 25 nominal species. Ten labels
have 3–5 each (36 total). Recheck eligibility, duplicate groups, labels and
rights before a small grouped frozen-feature baseline. Compare against
majority and background-only controls. Keep the singleton tail for later.
This measures pipeline viability, with no claim about phone-photo accuracy.

E004 measured anatomical coverage only. Neither digits nor polygon harms
have been measured for identification. A unique number may be useless on
a new skull while its style or prefix correlates with collection or species.
Mask placement can also reveal collection or taxon and remove texture.
Start clean. Compare unchanged clean views against the same views with
matched sham polygons using out-of-fold predictions, reporting changes in
class scores and flips by specimen. That isolates sensitivity to occlusion
and mask appearance, not reliance on ink. Keep marked originals and E004
derivatives out of training. Any future experiment with real marks needs
separate clearance and independent review.

## Replay locally

From the repository root with the E002/E003 manifests, E003 proposals,
E004 jaw crops, pairs CSV and original preview cache in place, run

```sh
.venv/bin/python experiments/E005-jaws/panel.py
.venv/bin/python experiments/E005-jaws/jaw_audit.py
.venv/bin/python experiments/E005-jaws/coverage.py
```

The URL hashes preserve the selected subset if the cache grows. The
original ordered catalogue, path and content fingerprint must still match.
Source previews and native crops stay under runs/E005 (about 19 MiB).
No network, training, masked derivatives or review sheets used as inputs
to the gate. The audit overwrites its two small result CSVs.
