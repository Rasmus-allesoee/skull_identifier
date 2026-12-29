# AGENTS.md

This file is the mandatory entrypoint for every coding agent or maintainer working in this repository. Read it before editing. Keep it current whenever important new information/rules are added or changed.

The only instruction file for coding agents. Claude Code reads it through `CLAUDE.md`; Codex reads it directly. Edit it here only.

When you add a rule, merge or remove another so we avoid stacking up old or contradicting rules. Facts about the project belong in `docs/`, and the current situation belongs in `STATE.md`. This file is never a running log.

## Start here

Read STATE.md and check Git status. Follow links relevant to the question.
Before changing direction, check the experiment index, decisions and docs/lessons.md. Respect
uncommitted work. Leave the website and other projects untouched unless in scope.

The aim is the strongest honestly evaluated identifier for unfamiliar skulls, over as many species as the evidence can carry.
Explain biological and ML tradeoffs in plain language. Challenge assumptions,
including the current plan. A default is a starting point, never a veto on ideas.

## Fast research loop

- Ask a question, run the cheapest informative test, inspect errors, decide.
  Sketches can live in ignored scratch/. No paperwork for throwaway probes.
- For a result worth remembering, take the next E### in experiments/INDEX.md.
  Record the question, evidence, limitations and decision once. Link the small
  outputs in results/E###/. Negative results count. For costly work, first say
  what evidence would change the decision and what budget stops the run.
- Try distant ideas in experiments/E###-slug/.
  Run connected experiments together when efficient, without waiting for another
  prompt. Isolate causes when it affects the decision.
  Reuse one evaluator and frozen splits for comparisons. Promote useful code,
  remove obsolete switches and keep discarded ideas recoverable in Git.
- Put durable changes of direction in docs/decisions.md. Keep the plan editable.
  Update STATE.md at handoff with the current best evidence, live jobs, blockers
  and a concrete next step. Avoid repeating full experiment narratives.

## Evidence and stewardship

- Distinguish search hits, media links, verified photographs, physical individuals
  and validated predictions. Record provenance, rights and uncertain labels.
  Keep uploads private. Never silently treat website submissions as training data. Read a server's
  robots.txt before the first request and obey its waiting times.
- Split by physical individual and duplicate group before augmentation. Screens,
  crops, scans and alternate views of one skull travel together. Keep labels,
  accession text, file names and evaluation metadata out of model inputs.
- Look before anything learns. Judge a random sample of at least 96 crops of every source by eye
  with skullbench.look, and every single 3D model, and keep the verdicts. No source teaches or is scored until it passes. Cards with
  names once reached an encoder because nobody had looked (E017).
- For every new source, tabulate label against backdrop, provider and preparation
  before scoring. Record confounds on its card in datasets/, not only in a report.
  Check that the pictured animal and its locality match the name. Before using it as
  references, test with that source left in as well as out, and add a photographic style
  only for all likely competitors together. Tests must include the confusable species.
- Explore on development data. Use a reserved test only for milestone estimates.
  Log the reason and version in that experiment. If test evidence guides design,
  reclassify it as development data and obtain a fresh test before final claims.
- Prefer local work. Estimate disk and compute before scaling. Never spend Google
  Cloud credits here, they belong to another project. Free GPU hours elsewhere are fine once
  the owner has made the account. See D017.
- Raw records, images, user notes, credentials, weights and generated runs stay
  local, apart from private training copies and runs on Kaggle under D017.
  Review staged paths and contents before publishing.

## Implementation and Git

- src/skullaudit/ owns discovery, src/skullid/ inference and src/skullbench/ the
  shared evaluator, masks, hashes and reference bank. Import those rather than
  another experiment's folder, and promote code a second experiment needs.
  Inference must work without benchmark keys, truth tables or the harness.
- Keep source-specific assumptions in adapters and reusable behavior in tested
  modules. Prefer a simple file interface over a new service. Document inputs,
  outputs and failure modes when adding stages. See docs/workflow.md.
- Use make check before verified checkpoints. Add a regression test when fixing
  a consequential failure. CI uses synthetic fixtures and small aggregates.
- Commit coherent verified work locally with a short prefixed subject such as
  feat:, fix:, exp:, docs: or ops:. Follow the binner body format with lowercase
  headings `what changed` and `why` in that order, separated by a blank line.
  Give each heading unwrapped bullets, one per line.
- Give every experiment its own branch exp/E###-slug from main and push it as you go. When it is closed, open a
  pull request that says what was asked, found and decided, and merge it with a merge commit once CI passes. A failed idea
  merges its report and results without the code nobody needs. main always works and holds the best model so far. Small
  fixes to docs and rules may go straight to main. Review what goes out, the repository is public. Keep raw
  assets private. Never change visibility or contact third parties without authorization.
