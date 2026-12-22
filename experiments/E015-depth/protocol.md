# E015 · How much do more finds per species help?

Written before any encoder scored a new skull. Counts are filled in when the sets are locked.

## Questions

1. Where does the gain from more finds per species stop?
2. Does a small trained layer on BioCLIP 2 beat species averages once there is enough data?
3. Can known species outside the list, used as "another mammal", make the identifier refuse strangers?
4. Do the old ten species recover what the longer list cost them?

## Photographs

- **Source.** iNaturalist only. The Smithsonian's "skull" images of these species are scanned ledger
  pages. Observation.org excludes AI agents in robots.txt, so its photographs stay out, like Paris,
  Berkeley and Chicago before.
- **Leads.** All records marked as bone, in the bone project, or with the word for skull in one of
  thirteen languages. Scarce species also get a scan of records that nobody marked as a living animal.
- **View.** One photograph from below per physical skull. A small view model, trained on E014's picks and
  blind to species, orders the thumbnails. A person decides.
- **Held.** The same rules as in E014. Not seen from below, mostly covered, less than about half a skull,
  outside the range, or an animal that contradicts its label.
- **Pooling.** The E014 references, its spent confirmation and its reserve join the references.

## Unseen confirmation, locked before scoring

Uploads after 1 May 2024 by observers who appear in no earlier set, up to twelve per species, one
skull per observer and species. They are drawn in hash order before any reference is chosen, so
references get what is left. No species keeps more than half of all its finds, old ones included,
unseen. Observers never sit on both sides.

**Strangers.** Thirty-eight outside species teach "another mammal". The confirmation meets two kinds of
stranger, reported apart. New skulls of taught species show whether known neighbours are caught. Skulls
of twenty species that never taught anything show what happens with the truly unknown. Both kinds
mix northern European finds, such as moose and reindeer, with mammals from elsewhere. Skulls from E014's
stranger sets are spent, so they teach.

## Locked

15,241 marked records gave 24,834 thumbnails, 13,109 got the full look of the view model and a person
judged 2,320 crops in three rounds. Another 18,706 unmarked records of six scarce species held 39 with a
skull, of which ten show a usable palate.

| Set | Skulls | Use |
| --- | ---: | --- |
| deep-references-v1 | 798 | New references, with E014's 78 usable reserve finds |
| deep-confirmation-v1 | 164 | Unseen finds, scored once |
| outside-references-v1 | 193 | 38 species that teach another mammal |
| outside-confirmation-v1 | 145 | 57 new skulls of 24 taught species, 88 of 20 others |

Eleven species have twelve unseen finds, mink ten and hare six. Nine more have one to three. No bat,
stoat, polecat, weasel, mole or red squirrel find is left to test. Wapiti stay out, since they are too close
to red deer to count as another mammal. Sixteen species now have 30 or more
reference finds.

## Development

Ten folds by observer, as in E014. The score is mean species recall on finds, over species with at
least five, always with family recall and the old ten species beside it.

1. **Depth.** The frozen E014 recipe with 1, 2, 4, 8, 15, 30 and 60 finds per species, three draws each.
   Species join a level only if they have that many, and the same species are compared across levels.
2. **Trained layer.** Logistic regression on the same vectors, before and after style suppression, with
   species weighted equally. Its strength is chosen inside each training fold. Also its average with the
   species averages. No other architectures unless logistic regression wins.
3. **Another mammal.** Each outside species becomes one more average. The answer is "another mammal" when
   their summed share exceeds that of every listed species. In development each genus is also left out
   whole, which imitates the untaught. The cost is the share of listed finds turned away.

**Rule.** The frozen E014 recipe with all new references is the default. A change is adopted only if
it gains at least one point of species recall without losing family recall, or refuses at least half
of the left-out strangers while turning away at most one in ten listed finds. The simpler wins a tie
within one point.

## Confirmation, once

Three arms name every unseen skull. The E014 model as shipped, the E014 recipe with the new
references, and the frozen E015 setting. Report every species, family, false alarms, the old species,
95% intervals, clear and hard photographs, and strangers named. No choice follows from it.
The owner's skulls are scored again as a private test, with and without length.

## Budget

No new weights and no cloud. About two hours of encoding on this machine and 2 GB of photographs.

## Amendment 1, development done and unseen skulls still unscored

**Depth.** The gain has not stopped. Thirteen species with at least 33 finds go from 66.5% of species at
eight finds to 69.7% at fifteen and 72.8% at thirty. Eight species with at least 66 finds reach 77.3% at
sixty. Each doubling now adds two to three points.

**Trained layer.** Strength 0.0003 names 73.2% of species and 90.6% of families, against 71.5 and 90.2% for
the averages. Every training fold chooses that strength. Species with 30 or more finds gain 3.7 points and
those with 5 to 29 lose 2.3. Without style suppression the layer reaches at most 70.1%, averaging it with
the species averages does not help, and shrinkage 0.15, 0.3 or 0.8 does not either. It passes the rule.

**Another mammal.** When one in ten listed finds may be turned away, it catches 46% of the taught outside
species and 33% of the left-out ones, against 19 and 18% for low similarity. It fails the rule, which asks
for half of the left-out ones, and stays out of the frozen setting.

**Old species.** On the 84 finder foxes of E014 the averages now name 39 instead of 60, because raccoon
dog and dog became stronger. The layer names 47.

**Frozen.** The E014 recipe on all new references plus the trained layer at 0.0003. The similarity
threshold is reset to turn away one in ten listed finds, as in E014.

**Fourth arm.** The unseen outside skulls are spent by any scoring, so the class is measured on them too,
on the averages, where it did best, with its margin fixed above. It cannot be adopted from that result.
