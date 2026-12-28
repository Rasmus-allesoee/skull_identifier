# Source register and audit protocol

[Results](../experiments/E001-global-audit.md) · [Tables](../results/E001/)

**Cards in use** · [Naturalis palatal references](naturalis-palatal.md)
· [Independent palatal panel](independent-palatal.md)
· [Fox and squirrel confirmation set](confirm-fox-squirrel.md)
· [Fresh finds and museum weasels](fresh-palatal.md)
· [Thirty northern mammals](north-mammals.md)
· [Deep finds and other mammals](deep-finds.md)
· [Skulls from below, above and the side](skull-views.md)
· [Photographs for tuning](tuning-photographs.md)
· [Skulls from outside iNaturalist](scarce-skulls.md)

Access and reuse are separate questions. Keep original identifiers, author,
rights statement, retrieval date and derivative history. CC0 and CC BY are
discovery filters. Review provider terms and attribution before use. Keep
noncommercial, share-alike, no-derivatives, unknown and conflicting terms
separate. Recheck training, weights, redistribution and website display for
the intended use. No outreach has been sent.

## Source archives inspected

- [Naturalis Mammalia](https://doi.org/10.15468/d7gugd) · [DwC-A](https://api.biodiversitydata.nl/v2/specimen/dwca/getDataSet/mammalia).
  Join Occurrence.id to Multimedia.CoreId, require a skull preparation, species
  or subspecies rank, genus plus specific epithet, individualCount 1, matched
  caption and catalogue code and one distinct CC0 URL each for lat and pal.
  Omit Homo. The archive is the primary source. The raw name and inferred
  binomial can differ. The image includes the label and sometimes other parts.
- Naturalis [birds](https://api.biodiversitydata.nl/v2/specimen/dwca/getDataSet/aves),
  [fish](https://api.biodiversitydata.nl/v2/specimen/dwca/getDataSet/pisces)
  and [herpetology](https://api.biodiversitydata.nl/v2/specimen/dwca/getDataSet/amphibia-and-reptilia).
  The same preparation prefix found respectively 3, 2 and 17 records with
  CC0 media. Zero strict paired matches. Other vocabulary and image conventions
  may conceal skulls. No inference about total holdings.
- [MCPA2 synopsis](https://dept.dokkyomed.ac.jp/dep-m/macro/mammal/en/text/synopsis.html)
  reports 10,956 photos of 1,826 specimens in six views. The
  [code indexes](https://dept.dokkyomed.ac.jp/dep-m/macro/mammal/en/index_spec.html)
  yielded 1,824 anchors on 35 pages. Two specimens remain unreconciled.
  29 labels have ten or more. [Terms](https://dept.dokkyomed.ac.jp/dep-m/macro/mammal/en/text/copyright.html)
  permit noncommercial research and hobby use. Clarify bulk delivery and future deployment.
- [Alhajeri Lab](https://sites.google.com/view/alhajeri/research/specimen-archive)
  · [catalogue](https://docs.google.com/spreadsheets/d/1Q--zsAFxt7t9s7KlfvQsOdmA5mu765J6/edit).
  Seven museums, 9,183 rows. Excluding two genus-only groups, count unique
  museum/voucher pairs per OTU. Of 147 labels with 20+ vouchers, 128 span
  multiple institutions. First outreach priority. Request a small representative
  pilot, view metadata, terms for models and public use, and credit requirements.
  Check for shared MVZ and Smithsonian material.

## GBIF discovery

[Occurrence search](https://api.gbif.org/v1/occurrence/search?taxon_key=44&basis_of_record=PRESERVED_SPECIMEN&media_type=StillImage&q=skull&limit=0)
uses Chordata, preserved specimens and still images. See [18 search terms](../configs/discovery.json).
Fetch by institution up to 6,000 per term with separate USNM order sampling.
Pages may repeat, skip records or contain records with missing codes. Collapse by
GBIF key, then by exact URL for candidate counts. An explicit media title or
description must mention a skull term and pass the exclusions in report.py.
Do not infer photo rights from the occurrence. View-only and missing text need
a separate sampling pass. A catalogue proxy combines institution, collection
and catalogue number. Unresolved duplicates, labels and identifiers remain.

| Lead | Evidence and next route |
| --- | --- |
| [USNM](https://doi.org/10.15468/hnhrg3) · [Open Access](https://github.com/Smithsonian/OpenAccess) | 1,397 explicit CC0 link occurrences. Inspect media titles before downloading. Full multi-division archive transfer stopped for size and speed. |
| [Berkeley MVZ / Arctos](https://doi.org/10.15468/uwudf9) | 1,726 explicit CC BY links. Recover direct media URIs and verify availability. |
| [London NHM](https://data.nhm.ac.uk/) | 615 explicit CC BY links. Test current media resolver and TIFF previews. |
| [Paris MNHN](https://science.mnhn.fr/) | 1,581 screened records. Untitled media need verification. |
| [Yale](https://collections.peabody.yale.edu/) · [Rotterdam](https://www.nmr.nl/) · [UCMP](https://calphotos.berkeley.edu/) | Inspect secondary media, discriminate preparation types and reject cards. |
| [Chicago Academy](https://doi.org/10.15468/ebxyjx) · [Field Museum](https://doi.org/10.15468/n4zgxw) · [Harvard MCZ](https://doi.org/10.15468/p5rupv) | CHAS, FMNH and MCZ together show 11,286 explicit NC link occurrences. Confirm collection identity and permissions before acquisition. |
| [Białystok skull collection](https://www.gbif.org/dataset/d575892e-2395-4c1f-a948-6093c9b43392) | Zero still-image hits on the dataset query. Potential contact, no current image count. |

For a repeatable large release, request a [GBIF download](https://www.gbif.org/occurrence/download)
with DOI or use versioned provider archives. datasets.csv maps each GBIF dataset
key to a count. Resolve via https://www.gbif.org/dataset/ plus key. providers.csv
counts link occurrences before URL deduplication. Columns cc0/by/nc/sa/review
cover explicit candidates only. open_view, open_other and open_excluded cover
other CC0/BY links. The wider survey is incomplete by design.

## Field and web imagery

- [Skulls and Bones](https://www.inaturalist.org/projects/skulls-and-bones)
  and [Skulls of North America](https://www.inaturalist.org/projects/skulls-of-north-america)
  were paged with Chordata ID 2, research grade and photo license cc0 or cc-by.
  Recheck every photo license after deduplicating observation IDs. Species rank
  only for the overlap table. Group by encounter and photographer. Verify the
  identification and which skull is depicted. The [open data collection](https://github.com/inaturalist/inaturalist-open-data)
  offers an alternative bulk route. Additional project IDs in field.json are
  Southern Africa 15561, New Zealand 2897, Virginia 280785 and CS 194914.
  The text row searches descriptions. Counts overlap.
- [AnimalClue](https://github.com/dahlian00/AnimalClue) has gated
  [bone detection and segmentation data](https://huggingface.co/datasets/risashinoda/bone_yolo).
  Check per-observation conditions, skull subset and iNaturalist overlap before use.
- [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Mammal_skulls)
  returned 264 direct mammal files and 13 subcategories. The equivalent bird
  category returned 101 and 31. Recurse by file ID and audit original source,
  captions and rights. Direct category results miss nested and translated names.

## Leads for further investigation

| Source | Role and remaining question |
| --- | --- |
| [Skullsite](https://skullsite.com/) | Almost 1,600 bird species advertised. Seek voucher counts and individual rights, especially [museum exceptions](https://skullsite.com/skullpage/raphus-cucullatus-dodo/). |
| [Skull Base](https://skullbase.info/disclaimer.php) | Rotations under BY-NC-ND. Hold pending specific permission. All frames belong together. |
| [Animal Diversity Web](https://animaldiversity.org/collections/spinning_skulls/) | Michigan spinning skulls and closeups. Check legacy formats, providers and rights. |
| [Florida Museum](https://www.floridamuseum.ufl.edu/envarch/resources/fish-atlas/?id=species) | Fish atlas. Many isolated bones, useful for anatomy rejection tests. |
| [MorphoSource](https://www.morphosource.org/) · [bat CT repository](https://zenodo.org/records/4960529) · [Florida photogrammetry](https://www.floridamuseum.ufl.edu/envarch/fish-photogrammetry-project/) | Separate synthetic experiment. Check mesh terms and overlap. Additional renders never increase specimen counts. |
| [Blair, Khidas and Marshall 2025](https://doi.org/10.5281/zenodo.15038538) | 479 surface scans of 16 North American carnivores under CC BY 4.0, about 30 skulls each, and 14,467 studio photographs of 160 other skulls. Red and arctic fox, wolf, coyote, bobcat, Canada lynx, three bears, raccoon, striped skunk, North American otter, wolverine, American marten, fisher and American mink. 16.8 GB of scans and 3.3 GB of photographs, too much for the Mac. Nothing downloaded yet. |
| [Sketchfab](https://sketchfab.com/) | 3D models. The search of E018, made for scarce species, already holds about 550 downloadable skulls of some 170 named mammals, a few of them extinct. The Mammal Research Institute in Białowieża alone offers 132 models under CC BY, with stoat, weasel, both polecats, martens, mole and hedgehogs. The search of E019 found 2,969, of which 771 of 293 species passed a look at their preview. Downloads need an account. Models tagged NoAI may teach, see D023. The owner's own models show skulls of the private test. |
| [iNaturalist through GBIF](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7) | 5,052,915 checked mammal records with place, picture address and marks. 42,625 are marked as bone. About 13,700 more of white-tailed and mule deer, raccoon and opossum than we have looked at. A route that asks nothing of iNaturalist itself. Counted on 28 December 2026. |
| [Mammal records sorted by kind of evidence](https://doi.org/10.5281/zenodo.17177962) | 1,326,100 records of North America, 97,454 sorted as dead. 92,381 of them are new to us with an open picture, and 26 of 430 random ones show a skull. Mostly raccoon, deer and opossum. |
| [Figures of scientific papers](https://zenodo.org/communities/biosyslit) | 1,062 open skull figures name 928 living mammals, 767 new to our models. Found through captions in DataCite. Expert names, a scale or length in 420 captions, museum style. Not yet looked at. |
| [Dog and cat skulls in CT](https://doi.org/10.1038/s41597-024-03572-x) · [mammal bones as point clouds](https://zenodo.org/records/19065971) | 399 dogs of 152 breeds with wild relatives, and scans of several hundred mammal species. Leads for the search for 3D skulls. |
| [Dryad](https://datadryad.org/dataset/doi%3A10.5061/dryad.j0zpc86x9) · [Zenodo](https://zenodo.org/) · [Figshare](https://figshare.com/) | Search for raw image archives, inspect file lists. A rodent study with thousands of observations has under 1 MB deposited. No large verified training archive counted here. |
| [iDigBio](https://www.idigbio.org/) · [Australasian collections](https://www.ala.org.au/) · [DiSSCo](https://www.dissco.eu/) · [Europeana](https://www.europeana.eu/) | Further aggregator searches. Match provider IDs against GBIF before counting. |
| [NHM Denmark](https://snm.ku.dk/english/) · [Aarhus](https://www.naturhistoriskmuseum.dk/) · local collectors | Prioritize independent, expert-identified phone photos of local lookalikes. Obtain explicit consent and retain an untouched evaluation cohort. |

## Reproduction

Run from the root with a fresh data/raw directory for a new snapshot. Preserve
previous caches separately before refreshing. Cached pages are reused by path,
so changing queries also needs a fresh cache. Archive SHA-256 values and GBIF
page hashes identify this run. Live endpoints can drift. runs/audit contains
aggregate tables, while runs/pairs.csv and runs/review.jsonl contain candidate
links and stay local. Save reviewed aggregate results under a new experiment ID.
Do not publish cached API payloads, private coordinates or observer records.
