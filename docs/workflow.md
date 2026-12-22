# Research workflow

## One home per fact

| Where | What belongs here |
| --- | --- |
| STATE.md | Replaceable handoff and next question |
| docs/plan.md | Product goal and revisable research agenda |
| docs/decisions.md | Decisions that constrain future work and when to revisit |
| datasets/ | Source register, then one card per dataset actually used |
| configs/ | Small recipes shared across runs |
| experiments/ | Index, short notes and optional exploratory code |
| results/E###/ | Compact tables, hashes and other shareable evidence |
| data/, runs/, scratch/ | Ignored inputs, generated outputs and disposable work |

A new dataset card needs a source/version, permissions, sampling unit, inclusion
criteria, duplicate policy, role and known confounds, since cards carry warnings
between experiments. Add detail only when it changes interpretation. A new experiment can be four paragraphs answering
what we asked, what we ran, what happened and what changes next. Include the
command, data snapshot, split, random seed and evaluator where relevant.
When multiple runs matter, give each a local directory and keep a small table
with run ID, code revision, config, input hash, runtime, metrics and decision.
Introduce a shared runner once repeated work justifies it.

## Stage boundaries

1. Preserve source evidence locally. Capture a provider identifier, original
   determination, rights, asset URL and checksum before transforming images.
2. Join each asset to a stable physical specimen key. Keep claimed names and
   accepted taxon IDs separate. Track possible duplicate groups across sources.
   Rejects stay explainable with a reason. Sharing a name is never a specimen join.
3. Keep the review queue private. A training manifest should reference the asset
   hash, group, reviewed label and rank, view, crop version, source, permission
   and split. Cache derivatives by input and transformation version. Keep raw
   screenshots and sensitive locations outside Git.
4. Evaluate a specimen once for each protocol. Measure transfer across providers
   and photographers, unknown rejection and accuracy by rank. Compare one view
   with multiple views on the same individuals. Record what the model saw.
5. Export only inference dependencies, preprocessing, taxonomy and calibration
   together. Keep the website integration independent from research tooling.

## Flexibility

The main comparison should stay stable long enough to answer a question.
A breakthrough can replace the metric, representation or taxonomy. State why,
version the changed protocol and rerun the previous best for a fair comparison.
If a speculative direction is cheap, run it before designing an abstraction.
