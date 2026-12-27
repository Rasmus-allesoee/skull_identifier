# Skulls from outside iNaturalist v1

**Role.** Five sets, locked on 24 December 2026 before any model named them. `scarce-finds-v1`, `scarce-collections-v1` and `scarce-strangers-v1` were
scored once, on 27 December 2026 for E018, and are spent. They may teach from now on. `scarce-teachers-v1` and `scarce-teachers-v2` teach.
**Source.** Finds come from Naturbasen, Artsobservasjoner, Arter.dk, naturgucker, Mammals of Russia, iMammalia, Biofokus and Explore Your Shore. Collections are
21 museums and websites, and shops, that never taught, among them the Swedish Museum of Natural History, Skull Base, Animal Diversity Web, Wikimedia Commons, Lapland, Tampere, Rotterdam,
Harvard, Yale, the Field Museum, Florence and web shops. Teachers are new skulls from Vancouver, Tallinn, Kansas and Porvoo, which taught before. Strangers
are iNaturalist finds of genera that never taught or only measured progress, plus close kin from the collections.
**Rights.** Mixed and often all rights reserved. The owner approved private use. Never publish the photographs.
**Unit.** One row is one photograph and at most one per skull and side. `finder` is a hash of the person or museum number, `record` a hash of the skull.
**Inclusion.** Every robots.txt was read first and sites that turn agents like ours away were left alone. A sorting model that sees no name proposed
pictures, then a person judged 3,400 of them and every crop. Counts are in the [E018 protocol](../experiments/E018-scarce/protocol.md).

| Set | Photographs | Skulls | Below | Above | Side |
| --- | ---: | ---: | ---: | ---: | ---: |
| scarce-finds-v1 | 275 | 195 | 68 | 68 | 139 |
| scarce-collections-v1 | 396 | 253 | 96 | 117 | 183 |
| scarce-strangers-v1 | 385 | 291 | 99 | 117 | 169 |
| scarce-teachers-v1 | 408 | 254 | 136 | 194 | 78 |
| scarce-teachers-v2 | 436 | 284 | 147 | 276 | 13 |

## Known confounds and faults

- **Portal names can be wrong.** Ten kept photographs had teeth of another animal, most of them foxes or dogs filed as badger, and were dropped. Finds of
  look-alike species were checked enlarged, common species less closely, so a few wrong names may remain.
- **People post the same skull in two places.** Thirteen finds were copies of iNaturalist photographs that taught or tested before. They and everything else by the
  same finders were removed. Hashes found seven that vectors had missed.
- **Few skulls per scarce species.** Among finds there are two skulls each of stoat, weasel, polecat, red squirrel and mole, three hedgehogs, six stone martens and
  seven pine martens. No bats. A rate per species means nothing there.
- **Collections are clean, frontal and often on black or white.** They say little about finds. Skull Base prints the animal's name in a corner, which was painted over, and its
  scale bar and logo remain. Web shops may show replicas or a wrong name.
- **Names on the bone.** Skulls with a readable species name were dropped. Museum numbers stay.
- **Teachers are lopsided.** 110 of the 408 are mink from Vancouver, where the earlier stoats and polecats lay on the same green cloth.
- **Region.** Finds are Danish, Norwegian, German and Russian. Many collection skulls are American, also of species that live in both places.
