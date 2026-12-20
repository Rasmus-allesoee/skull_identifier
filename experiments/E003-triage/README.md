# E003 · Which skull crops need review?

21 December 2026 local time · [Frozen protocol](protocol.md) · [Results](../../results/E003/summary.csv) · [View decisions](../../results/E003/views.csv) · [Ink scenarios](../../results/E003/ink.csv)

**Keep assisted review for every crop.** It retained 19 of the 20 reference-usable
views. Allowing even the conservative passes through unchecked let two badly
damaged crania through. Quarantine markings at the view level. Keep the clean partner.

## Design

The rules and metadata selection were committed as `eff2181` before fetching
any fresh photos. E002 development had five unsafe passes for the pixel rule
and none for the conservative rule. E003 uses 20 new catalogue pairs, one
each from RMNH and ZMA for each of ten species. All 40 URLs were outside the
prior list. All decoded and the 40 file hashes were unique and distinct from
the 116 photos already cached. This check cannot exclude reshoots or specimens
catalogued twice.

First I reviewed the paired E002 warm crop proposals visually without source sheets
or rule decisions, recording [accept, hold or reject](first.csv). Next I checked
the original sheets and enlarged ambiguous details, recording [reference judgments](reference.csv)
before comparing the automated decisions. Both passes were by the same AI reviewer.
This approximates assisted manual review. There was no independent human
annotator or expert verification. Review counts measure workload in views, not
time. These are development results on deliberately selected species. The two
views of a specimen are correlated. No method was trained.

## What passed

Of 40 crops, the second review judged 20 useful as supplied and 20 unsafe for
immediate use. Unsafe here includes obvious damage as well as data leakage.
The hazard counts overlap. Six crops had labels, logo or barcode, ten had
clear or possible ink, and seven had severe damage or other anatomical problems.
No fresh isolated jaw appeared. Both E002 jaw views triggered the pixel rules
in development. **Jaw rejection remains unvalidated on new cases.**

| Method | Unsafe / accepted | Unsafe passed / 20 unsafe | Useful lost / 20 useful | Specimens with useful views | Complete useful pairs | Reviews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Crops as supplied | 20/40 | 20 | 0 | 15 | 5 | 0 |
| Pixel rules | 12/28 | 12 | 4 | 13 | 3 | 0 |
| Conservative, pal only plus pixel rules | 2/15 | 2 | 7 | 13 | 0 | 0 |
| Assisted review | 0/19 | 0 | 1 | 14 | 5 | 40 |
| Conservative passes plus review of remaining crops | 2/21 | 2 | 1 | 14 | 5 | 25 |

The hybrid is a simulation using the same first-pass calls. The automated rule
would have saved 15 inspections but admitted 16p and 19p, one from each
collection. Neither carried visible text. Both had substantial structural loss.
The conservative rule held all six card cases and all ten ink cases. All ink
cases were lat views, so excluding lat does not establish that the rule
recognizes ink. Pixel filtering alone passed eight of ten ink cases and two
of six card cases, including 16l with the species name written out.

The first review held a tiny bat crop (02p) that showed clear teeth and outline
on reinspection. It kept 12/12 useful RMNH and 7/8 useful ZMA views. Zero
observed unsafe passes gives no assurance of zero risk. A different reviewer
might disagree on small or damaged specimens. Five rejected card views merit
manual recropping (02l, 10l, 11l, 18l, 18p). No recrop is counted as a recovery.

## Ink and data loss

Nine proposals showed apparent numbers on bone and one showed partial strokes.
No taxonomic word was confirmed on bone. Taxonomic text on cards is a separate
hazard. A number may be unrelated to anatomy yet encode a museum or accession
series associated with a species. The experiment measures exposure and yield,
not whether a trained model actually exploits it.

| Reference policy | Useful views | Specimens | Pairs |
| --- | ---: | ---: | ---: |
| Exclude both views whenever either shows ink | 13 | 8 | 5 |
| Exclude only affected views and other unsafe crops | 20 | 15 | 5 |
| If six localized marks can be safely masked | 26 | 15 | 11 |
| If all eight otherwise useful ink-only crops can be cleared | 28 | 16 | 12 |

The final two rows are hypothetical. For 07l, 12l, 13l, 14l, 15l and 20l
the number appears localized away from the tooth row. These six each have a
clean partner. Recovery would mainly improve multi-view coverage. 04l has
large writing across a small skull and 09l has uncertain strokes near the
outline. Two more marked crops have other problems. Do not count them as
ink-only losses. Preserve originals locally and treat any masked version as
a separate derivative of the same specimen. Avoid inventing missing anatomy.
Before accepting a mask, check that it removes all strokes while preserving
teeth, contour, sutures and foramina. Later test whether mask placement itself
becomes a cue.

## Replay

From the repository root with the E001 pair list and E002 warm outputs present:

```sh
D=experiments/E003-triage
.venv/bin/python "$D/develop.py"
.venv/bin/python "$D/panel.py"
.venv/bin/python "$D/evaluate.py"
.venv/bin/python "$D/ink.py"
.venv/bin/python "$D/examples.py"
```

The panel script fetches only missing selected photos and checks selection
identity. The evaluator binds frozen ratings to a digest of source IDs, bytes
and crop coordinates. Compare runs/E003/{summary,views,ink}.csv with results/E003.
Local examples.png and the review panels are for inspection only. Keep the
whole sample in development. Do not use any review sheets for training.
