# Skull AI

## Product and first decision

Identify one non-human animal skull from one or more photographs. Return a supported species plus up to five alternatives, a broader taxon when warranted, or an explicit inconclusive result. Begin worldwide discovery now. Start model experiments with mammals unless another group yields better verified coverage. Prioritize Danish and European species for collecting independent phone tests. No geographical exclusion by default.

The first research question is whether a model trained on curated museum photos can identify a new individual's skull on a kitchen table. The second is how often an additional view turns a correct family result into a correct species result without increasing false claims.

## Evidence and priorities

See the [source inventory](../datasets/README.md) and [first audit](../experiments/E001-global-audit.md). Start with the Naturalis pairs. Acquire field validation material separately. Expand as soon as label quality, independent specimens and transfer tests justify it.

## Before training

- Store a versioned SQLite manifest outside public Git exports. Track source, stable record and asset IDs, institution, collection, voucher, original determination, qualifier, determiner/date, accepted taxon ID and lineage with backbone version, photographer, license URL and credit, retrieval date, view, part, age, condition, quality, duplicate group, review status and split. Preserve provenance through corrections and withdrawals. Separate permission for fetching, training, displaying images and distributing weights. Keep ambiguous terms on hold. Respect provider bulk access rules and rate limits.
- Inspect a stratified random 50 candidates per source plus rejected examples. Confirm actual media, scale, sharpness, view and correspondence to voucher. Distinguish dorsal, ventral, lateral, frontal, oblique, isolated jaw, plates and non-skulls. Flag damage, juveniles, captive breeds and uncertain IDs. Quarantine conflicting labels, hybrids and unresolved splits at the last defensible rank. Get specialist checks for difficult taxa.
- Resolve cross-portal duplicates using institution + collection + catalogue number, original IDs, exact hashes and reviewed near-duplicates. Group all related assets before splitting. Mask text, handwritten identifiers and labels. Test sensitivity to scales, backgrounds and museum style. Retain relative anatomy. Only use absolute size with a reliable scale or user measurement.
- Publish a coverage table by accepted species, unique specimens, sources, views, rights and region. Compare world, Europe and Denmark using the same evidence rules. First engineering target is 10–30 species with roughly 10+ individuals each, including close relatives. Expand immediately where data allow. Thin classes may support parent-level supervision or unknown tests. Five vouchers are a discovery flag, insufficient for a reliability claim.

## Model experiments

1. Freeze split IDs and run majority and frozen pretrained encoder baselines. Compare DINOv2-small and a compact supervised ResNet with the same crops, linear species classifiers and specimen-balanced sampling. Check pretrained weight terms and possible exposure to public test images. Cache embeddings. Keep a fresh private test for this reason.
2. Compare intact photo against cropped skull, then modest rotation, perspective, exposure and background augmentation. Avoid crops removing teeth or rostrum. Inspect errors before adding segmentation. Fine-tune the final blocks, then compare higher resolution for difficult relatives. Record seeds, training cost, memory, time and artifact sizes.
3. Compare one view, averaged logits across distinct views and learned view pooling with missing-view training. Evaluate matched individuals with identical first photos. Reject mixed specimens and duplicate uploads where detectable. Offer a specific next view when evidence supports that recommendation.
4. Compare summed descendant probabilities with auxiliary genus and family heads. A closed species set can assign all mass to one family even on an unfamiliar skull. Train and validate an input quality and unsupported-input decision separately. Test score thresholds and feature-distance signals. Calibrate each rank on held-out data including unsupported species and phone images. Use the deepest supported consistent rank. Abstain when none qualifies. Never force six guesses or renormalize displayed scores. Suppress species percentages until calibrated for the intended use.
5. Test optional find region and measured length as additional inputs against image-only results. Include missing, imported and incorrectly localized specimens. Avoid hard exclusions from location. The owner wants both later, once the image model is sound. src/skullid/evidence.py multiplies independent terms and ignores missing ones. Length is an optional input since E014. Find region can join as another term with a floor for imported skulls.

## Evaluation and release

- Split by physical individual, keeping duplicates and derivatives together. Use grouped cross-validation while data are sparse. Reserve separate calibration data and a locked final test. Hold out entire photographers or museums for overlapping taxa. Test unseen species within known genera, unseen genera within known families and entirely unseen families separately. Rotate unknown taxa between development and final testing.
- Build a blind phone benchmark with permission, independently confirmed IDs, multiple people, angles, clutter, damaged skulls and poor light. Add non-skulls, unrelated bones, replicas and multiple animals. Keep existing website specimens together even across reshoots. Report when a species occurs in only one source and transfer cannot be estimated.
- Report specimen-level macro top-1, top-5 and top-6, confusion by relatives, rank accuracy, Brier score, reliability diagrams, unknown false acceptance, precision versus fraction answered and paired improvement per extra view. Give counts and specimen-bootstrap intervals by source, taxon, view and condition.
- Provisional goal for confident species answers is 95% precision on independent phone cases. Select thresholds on validation alone. Report coverage and confidence intervals alongside precision. If evidence is weak, keep the tool experimental or restrict the supported rank. Compare every expansion against the frozen baseline and monitor regressions on existing species.

## Delivery and resources

- The Intel Mac has limited free space. Check it before each batch. Keep a 1 GiB bounded pilot cache, metadata and thumbnails. Stream approved images into resized derivatives, with checksums and re-fetch references. At 200 KB each, 50,000 images take 10 GB. Full Naturalis sheets are much larger. See E001. At 768 float32 values each their embeddings take about 154 MB. Budget extra for checkpoints, caches and backups. Verify new SSD capacity separately from RAM.
- On the 48 GB Mac benchmark PyTorch MPS on a representative subset before choosing batch size or resolution. Measure full epoch time, memory pressure and CPU fallback. Start with zero cloud spend. Consider external SSD storage before renting compute. Use paid training only after a measured bottleneck and agreed cap.
- Keep training separate from the Next.js site. Prototype a lazy-loaded /identify route with local photo preview, single or multiple views, quality guidance and clear coverage limits. Benchmark a compact exported ONNX model in a worker on actual phones, including load, peak memory, latency and numerical parity. Recheck calibration after quantization. If infeasible, evaluate a small rate-limited inference endpoint with explicit upload consent, file and pixel limits, metadata removal, no retention by default and measured cost.
- Version the model, preprocessing, taxonomy and calibration together. Return status, best supported rank and taxon, calibrated confidence when available, alternatives, supported scope and next-view prompt. Map to existing taxon IDs for species and Compare links only where records exist. No forced matches. Keep contributions and training consent separate. Collect reviewed corrections with opt-in, never auto-train on predictions. Ship behind a feature flag with rollback and accessibility tests.

## Milestones

1. Before the new Mac, resolve image delivery, audit source samples, request permissions and produce the verified coverage table. If depth is scarce, concentrate photography on missing relatives and independent test specimens.
2. On the new Mac, run the frozen baseline and source-held-out experiment. If performance collapses outside museums, prioritize field data before larger models.
3. Compare views, tune abstention and audit the phone benchmark. Choose supported taxa and ranks based on evidence.
4. Run a private website trial, measure mobile performance, then release only validated claims. Record each decision, dataset version and next experiment in a short changelog.
