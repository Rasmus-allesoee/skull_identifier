# Skull AI

An animal skull identifier for [Skull Collection](https://github.com/Rasmus-allesoee/skull_website). The research goal is to identify a previously unseen specimen from one or more photographs and know when the evidence supports only a broader taxon.

**Status** · [First test on many finders](experiments/E013-size-finders/README.md). With other people's finds as references, it names 80% of foxes, martens and red squirrels photographed by finders, and the right family for 98%. The setting was chosen on those skulls, so expect nearer 70% on new ones. Pine and stone martens are still often swapped, and it only knows ten species. Not ready for real use. Confidence remains untested.

[Current state](STATE.md) · [Research plan](docs/plan.md) · [Experiments](experiments/INDEX.md) · [Source inventory](datasets/README.md) · [Working agreement](AGENTS.md)

## First finding

[The global audit](experiments/E001-global-audit.md) identified 10,676 candidate pairs from Naturalis across 539 mammal species labels. These sheets contain identification text. Training candidates require individual review for identifiers and usable anatomy.

Browse the [species counts](results/E001/naturalis-species.csv), [museum and field overlap](results/E001/overlap.csv) and [institution survey](results/E001/providers.csv). Each column counts a different kind of evidence. Do not add them together.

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
