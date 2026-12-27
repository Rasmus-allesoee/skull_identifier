# Skull AI

An animal skull identifier for [Skull Collection](https://github.com/Rasmus-allesoee/skull_website). The research goal is to identify a previously unseen specimen from one or more photographs and know when the evidence supports only a broader taxon.

**Status** · [Thirty-three northern European mammals from three sides](experiments/E018-scarce/README.md). On clean skulls from museums, websites and shops it had never seen, it names 86% of species on average, and on photographs by people who found a skull outdoors 82%. It judges the skull and hardly the background. A second photograph from another side and a measured length both help. Weasels, stoats, polecats and martens found outdoors are still often confused, and one in three animals that are not on the list gets the name of a relative. A research prototype, not ready for real use.

[Current state](STATE.md) · [Research plan](docs/plan.md) · [Experiments](experiments/INDEX.md) · [Source inventory](datasets/README.md) · [Working agreement](AGENTS.md)

## First finding

[The global audit](experiments/E001-global-audit.md) identified 10,676 candidate pairs from Naturalis across 539 mammal species labels. These sheets contain identification text. Training candidates require individual review for identifiers and usable anatomy.

Browse the [species counts](results/E001/naturalis-species.csv), [museum and field overlap](results/E001/overlap.csv) and [institution survey](results/E001/providers.csv). Each column counts a different kind of evidence. Do not add them together.

## Name a skull

Photograph the skull from below, from above or from the side. Two sides are clearly better than one. Then run

```sh
PYTHONPATH=src .local/torch/bin/python -m skullid below.jpg side.jpg --length 82
```

It finds the skull in each photograph, works out the view by itself, ignores the length if you leave it out, and prints the best species with its family. A length that is badly wrong does more harm than none. This needs the encoder and the fitted model, which stay local because they build on photographs we may not share. See [E018](experiments/E018-scarce/README.md) for how to rebuild them.

## Get started

Use Python 3.12, curl and Make from the repository root. The metadata tools use the standard library. The local development environment adds testing, formatting and image inspection.

```sh
make setup
make check
make naturalis
```

The last command fetches a small public metadata archive on first use and writes candidate links to `runs/pairs.csv`. No images are needed. Optional commands:

| Command | Work |
| --- | --- |
| `make inspect` | Download 24 candidate pairs, cache locally and render `runs/pairs.jpg` |
| `make discover` | Cache multilingual GBIF pages, skipping completed pages |
| `make report` | Summarize cached GBIF pages offline |
| `make field` | Survey iNaturalist and selected Commons categories |
| `make survey` | Run all metadata sources and compute overlaps. Hundreds of public API requests on a cold cache |
| `make format` | Apply import and style fixes |

Use [the audit protocol](datasets/README.md) for limitations, refreshes and artifact meanings. Checks are offline after setup. No cloud account is required.
