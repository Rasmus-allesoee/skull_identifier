# E001 · Global availability audit

20 December 2026 · [Evidence](../results/E001/) · [Methods and source links](../datasets/README.md)

## Decision

Keep global scope. Begin with the Naturalis mammal archive. Test skull extraction
and taxonomic reliability first. Build an independent phone-photo evaluation pool
in parallel. There is enough evidence to justify this work, but no validated
training set or defensible public species count yet.

## What we measured

Run `make survey` followed by `make inspect` at the initial repository revision.
The audit samples some sources and exhausts specific archive versions. It cannot
establish an upper bound on global supply. Tables count different units.

| Source | Evidence | Important limitation |
| --- | --- | --- |
| Naturalis Mammalia | 117,595 occurrences, 48,713 CC0 media records, 13,592 skull preparations with CC0 media | Source names and catalogue numbers need review |
| Other GBIF records | 31,679 unique records across 116 datasets including a Smithsonian sample | Search ranking, missing fields, repeat pages and metadata errors |
| Two iNaturalist projects | 7,810 unique observation IDs, 6,863 pass species and photo checks | May contain other bones, groups or repeated individuals |
| MCPA2 | 1,824 indexed specimens under 333 labels | Noncommercial terms, skewed toward primates |
| Alhajeri Lab | 9,058 species-labelled vouchers under 541 labels | Catalogue only. No training access established |

### Paired museum photographs

Matching the caption stem, specimen code, single-individual field, CC0 media
and both lat and pal suffixes yields **10,676 candidate pairs**. Each pair
contains two distinct links. The 539 source binomials include historical names
and spelling variants. For example, Mustela eversmanii and Mustela eversmanni
both appear. Resolve them against a pinned backbone and current determinations
before generating classes. A paired view is still one specimen.

| Minimum pairs per label | Qualifying labels | Pairs retained |
| ---: | ---: | ---: |
| 1 | 539 | 10,676 |
| 5 | 232 | 10,115 |
| 10 | 155 | 9,600 |
| 20 | 101 | 8,843 |
| 30 | 71 | 8,128 |
| 50 | 48 | 7,228 |

The 101-label subset is an engineering opportunity, not a validation threshold.
Examples include 731 European moles, 653 red foxes, 302 least weasels, 281 stone
martens, 245 European polecats, 71 stoats and 16 pine martens. The uneven
representation makes macro metrics and closely related species essential.

The delivery check selects 24 vouchers by sorting SHA-256 of E001: plus the
catalogue number. All 48 large images decoded. Both orientations look plausible
on the contact sheet. Every pair includes cards or accession markings. Detached
mandibles, tiny skulls, damage, mixed backgrounds and rulers are common.
Some cards visibly name the species. A classifier could read its answer.
This sample verifies accessibility and illustrates risks. No expert has
confirmed these determinations or the diagnostic adequacy of all views.

Total sample size was 112,530,915 bytes. At that mean, 21,352 files would
take about 50 GB before intermediates. Use a bounded download cache, process
one batch at a time, and retain reviewed high-resolution crops plus provenance.
Do not reduce entire sheets to model input size before finding the skull.

### Broader museum supply

The GBIF survey found 97,653 still-image links after stopping at human records
where recognized. Of 3,700 distinct explicit CC0 or CC BY URLs, 3,608 had a
single catalogue association and named label under the filter. They represented
1,143 catalogue proxies across 538 labels. Only 13 labels reached ten proxies.
The 984 proxies with multiple view words are hints, not confirmed angle pairs.

The keyword skull returned 484,213 Chordata records. USNM alone accounted for
442,843. The first 300 rodent records and another 300 at offset 3,000, plus
up to 30 per other order, are a biased screen. Do not extrapolate it.
GBIF institution facets missed Naturalis entirely as a major provider.
A dataset facet exposed it. Repeated pages in the separate Naturalis search
produced just 7,721 unique IDs from 10,200 rows. We therefore used the provider
archive for the main estimate and excluded that pagination trial from GBIF totals.

A six-record exploratory check per source showed that the first media link
often led to skins at Rotterdam and catalogue cards at UCMP. Yale examples
also included birds in life. London, Berkeley MVZ and Paris sample requests
failed from this environment. Treat these as unresolved delivery routes.
A Smithsonian sample opened successfully. Record counts do not guarantee access.

### Field transfer

The project responses had 5,456 and 5,999 rows. After merging IDs and retaining
species-rank records with qualifying photos, there were 20,484 distinct CC0
or CC BY photo IDs, 2,088 observers and 770 names. Of the 6,863 observations,
5,212 were mammals and 793 birds. An exploratory look at 48 first eligible
thumbnails from early Skulls and Bones pages showed crania, isolated mandibles,
skeletons, partial remains and clutter. No estimated skull fraction is implied.

Exact matching yielded 41 names in common with Naturalis, 11 with at least
five records on both sides, six with ten, and just two with twenty.
These are targets for manual review. The field pools heavily favor North
America. Taxonomic reconciliation and targeted recruitment could change this.

| Working target | Museum pairs | Field observations |
| --- | ---: | ---: |
| Vulpes vulpes | 653 | 118 |
| Meles meles | 119 | 32 |
| Sciurus carolinensis | 17 | 53 |
| Procyon lotor | 14 | 676 |
| Erinaceus europaeus | 84 | 11 |
| Phoca vitulina | 78 | 10 |

Only two labels reached ten in both Naturalis and the separate museum screen.
Museum independence also requires checking shared vouchers and photographers.
Keep every reviewed image from this exploration in development if it informs
design. Recruit fresh independently identified phone specimens for final testing.

## Next experiment

Sample across skull sizes, backgrounds, source collections and rare/common
taxa. Include confusing pairs such as the two Martes species. Annotate cranium,
jaw and text separately. Compare a simple crop baseline with manual boxes.
Measure skull retention, remaining readable text, effective pixel width and
failures by stratum. Inspect text-only and background-only controls before
trusting any classifier. Scale automatic extraction only for strata where the
reviewed crops retain diagnostic anatomy and hide label cues.
