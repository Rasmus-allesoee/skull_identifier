# Naturalis palatal reference bank v1

**Role.** Training references. Development only.
**Source.** Naturalis Mammalia archive, CC0 media. See the [register](README.md).
**Unit.** One reviewed palatal crop per physical skull, 106 skulls, ten species,
collections RMNH and ZMA. Selected and reviewed in E006, E007 and E009.
**Use.** `skullbench.bank.load()` checks `naturalis-palatal-v1.sha256` and returns
records plus RGB and RGB + silhouette vectors. The file itself stays local.
**Duplicates.** Catalogue, occurrence, link, file and crop hashes checked. New
queries must also pass a reflected difference-hash review.

## Known confounds

- **All 8 red foxes are on blue grid paper.** Among the other species only one
  red squirrel (9-41) is. Measured in [backdrops.csv](../results/E011/backdrops.csv).
- One provider and near-identical framing for both collections.
- Preparation differs between RMNH and ZMA, for example bat jaws (E010).
- Collection names are provisional. No independent redetermination.
- One plantain squirrel is recorded from the Netherlands, probably captive or imported.
