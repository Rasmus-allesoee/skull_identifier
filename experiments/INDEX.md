# Experiments

| ID | Question | Decision |
| --- | --- | --- |
| [E001](E001-global-audit.md) | Where can we find paired skull photographs and independent field examples? | Prioritize Naturalis. Verify crops and labels before training. |
| [E002](E002-crops/README.md) | Can we retain cranial anatomy and remove identifiers automatically? | Use crops for assisted review. Keep clean single views. Test rejection before scaling. |
| [E003](E003-triage/README.md) | Can conservative filtering safely replace crop review? | Keep assisted review. Hold marked views individually. |
| [E004](E004-masks/README.md) | Can local masks preserve anatomy, and do compact jaws fool rejection? | Six candidate pairs recovered after one revision, zero new specimens. Keep jaw review. |
| [E005](E005-jaws/README.md) | Does palatal symmetry reject compact jaws? | Drop the gate. Same three specimens slipped through and three more clean crania were lost. |
| [E006](E006-baseline/README.md) | Do frozen features beat background cues on unseen individuals? | Yes on this pilot. Increase depth across collections before model tuning. |
| [E007](E007-depth/README.md) | Does balanced training depth help across collections? | A second specimen gained 7.6 points. Keep balanced sampling and test background removal on fixed groups. |
| [E008](E008-background/README.md) | Does foreground segmentation improve transfer? | Retain original crops. Test the exploratory original + silhouette combination on fresh groups. |
| [E009](E009-replication/README.md) | Does adding a silhouette help on fresh specimens? | +2.7 points at matched depth two. Keep fusion as a challenger after a repeated whiskered bat regression. |
| [E010](E010-views/README.md) | How costly is a different view and does a second help? | Mismatched RGB lost 21–29 points across four labels. Keep views explicit and paired capture optional. |
| [E011](E011-independent/README.md) | Does the reference work outside Naturalis? | 45% across four species in other museums, 8/17 finder foxes. Naturalis foxes all share a grid background. Fix reference diversity before adding species. |
| [E012](E012-transfer/README.md) | What closes the gap outside Naturalis? | BioCLIP 2 with style suppression. Confirmed once on unseen skulls, foxes 4/29 to 23/29. Cannot separate slender from plantain squirrels. Unbalanced references create new shortcuts. |
| [E013](E013-size-finders/README.md) | Does skull length help, and which recipe survives real finds? | RGB with style learned from real photographs and finds of every likely species as references. 80% of finds on development data, about 70% expected. Length stays off. E012's fox gain was partly a bias. |
| [E014](E014-thirty/README.md) | Can the identifier grow from ten to thirty species? | Yes. Confirmed once on 147 unseen finds, 67% species and 88% family, against 60 and 82% for the E013 recipe. Close-ups and an estimated museum style. Length becomes optional input. Unknown mammals are still named. More finds per species keep helping. |
| [E015](E015-depth/README.md) | Where does the gain from more finds stop, and do a trained layer or "another mammal" help? | Not before 60 finds, two to three points per doubling. Confirmed once on 164 unseen finds, 79% species and 92% family, against 72 and 88% for E014. A small trained layer is adopted. Another mammal catches half of the strangers and is not. Foxes and the owner's cut-outs got worse. |
| [E016](E016-views/README.md) | Can one model name skulls from above and the side, and does a second photograph help? | Yes. Confirmed once on 533 unseen photographs, 81% of species from below, 74% from above and 61% from the side, against 80, 67 and 55% for E015. A second photograph adds about ten points. Moose, cattle and horse join. Another mammal refuses six in ten strangers and is adopted. Fox repairs only win back what the longer list cost. |
