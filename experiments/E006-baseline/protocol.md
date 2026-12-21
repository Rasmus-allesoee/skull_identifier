# E006 · Frozen development protocol

Is there enough signal to pursue species classification beyond backgrounds?
Use just the 36 reviewed Naturalis palatal views across ten nominal species.
No masked crops, card text, markup or metadata in the feature vectors.
Keep one view per distinct specimen group. Exclude classes below three.
See panel6.py for trims, source checks, hashes and folds. Lock audit,
pixel digests, trims and splits together with this SHA-256

    cbd64473bc342b4450cff7134a5492fccca045f85d112f573664a4b9064333bb

Sort by label, collection, then salted catalogue hash, cycle folds 1–3.
For each fold use only the other two for classifier fitting. Compare

- Most frequent training label, alphabetical tie break.
- Frozen DINOv2-S/14 CLS on the reviewed crop.
- Same encoder and head on only the upper two background corners, each
  1/12 of crop width and height rounded down, juxtaposed horizontally.
  Inspect before use. This retains some imaging and aspect cues.

Fit inside 224 square with black padding, bicubic, RGB ImageNet normalization.
Use unit vectors, average per training class and normalize prototypes again.
Rank by cosine similarity, tie break alphabetically. No tuning. CPU only,
two threads, 72 single passes, 600 seconds maximum, 1 GiB new disk budget.
Use the pinned ONNX export SHA-256

    f22797eabf810a75e41de68d378541ebea372122b25c4ce3ef25ff618250c20a

Primary metric is mean class recall over pooled out-of-fold predictions.
Show per-group top-1, confusion, accuracy and collection breakdown.
Secondary checks reuse frozen vectors. Repeat without foxes (all three
on blue grids) in the same folds. For nine overlapping labels compare
pooled folds with leave-one-collection-out in both directions. No pooling
of predictions across protocols. These are development diagnostics only.
If crops beat both controls on pooled and fox-excluded macro recall, expand
specimen depth before tuning. Otherwise investigate shortcuts first.
