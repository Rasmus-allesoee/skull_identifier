# E019 · What the two audits cover

Written on 28 December 2026, before E019 starts. The research audit came first, and [its result](research.md) decides what is worth a training. The search for 3D skulls follows when E019 reaches that step.

## The research audit

**Question.** Which few ideas would make the identifier better for the most species, and what is the cheapest way to find out?

It begins with our own mistakes. The 284 misses on the old names and those of the rough probe with 101 names are sorted by cause, such as broken skull, bad crop, wrong name in the source, look-alike of the same size, look-alike of another size
and look-alike from another continent. An idea can only win what its cause holds, so this sets a ceiling for each.

| Part | What we want to know | Where we stand |
| --- | --- | --- |
| 1. Skulls and bones | What others reached with photographs, scans or measurements of skulls, teeth and bones, and which data they give away | 86% in collections, about 80% on finds, for 33 names |
| 2. Many species, few photographs | How to name hundreds of species when some have a thousand photographs and others ten | Old names fall from 87 to 75% when 101 are allowed |
| 3. From museum to phone | How to carry museum pictures over to photographs by the public. Plants have the same problem with pressed specimens | Museum skulls alone name 98 of 188 foxes |
| 4. Rendered and generated pictures | How to render 3D skulls so that they teach real photographs, how many are needed, and whether generated pictures help or harm | Never tried |
| 5. Place, size and several photographs | How others join a photograph with where it was taken, how large the thing is and more than one view | A rough rule for the place wins back about half of the loss |
| 6. Knowing when it is unsure | How to stop at genus or family, and how to refuse what is not on the list | 65% of strangers refused, no answer at genus |
| 7. A better eye | Newer encoders, sharper pictures, teaching on unnamed bone photographs first, and looking at teeth and other parts | BioCLIP 2.5, last 12 of 32 blocks tuned |
| 8. Small and fast | How to teach one small model by the two large ones, for a website or a phone | About 40 seconds a photograph on this Mac |
| 9. More photographs | Which open sources hold skulls of species we lack, and which photographs are most worth judging by eye | 680 species, 100 of them with 30 or more |

**How a source counts.** The paper itself is read, not only its summary. For each we note what was tested, whether the test had other animals, other photographers and photographs by the public, what the gain was against a fair
rival, whether code, weights or data are open, and whether anybody repeated it. A gain within one studio is written down as that. Papers behind a paywall go on a list for the owner.

**When a part is done.** Two rounds of searching in a row, following references backwards and forwards, bring no new idea.

**What comes out.**

- A table with every source and what it is worth to us.
- A ranked list of ideas, each with its ceiling, the gain we expect, GPU hours, what speaks against it in E011 to E018, the cheapest test and the result that would end it.
- At most five ideas go on to a test. The others stay in the list with the reason.

## The search for 3D skulls

**Question.** For how many species is there a real, correctly named and complete skull in 3D that we can use?

- **Where.** Sketchfab by the scientific name of every living mammal and by museum, since the first search only looked for scarce species. Then Smithsonian 3D, MorphoSource and the oVert project, Phenome10K, DigiMorph, MorphoMuseuM, African Fossils,
  Zenodo, Figshare, Dryad, OSF, sites of museums and universities in several languages, and sites for 3D printing. These are starting points, only some are checked. Each site's robots.txt is read first. Where programs are not
  welcome, the owner is asked for help or the site is asked for permission.
- **What is written down.** Species and who named it, real scan or sculpture, whole skull or part, with or without the colour of the bone, which specimen, terms, size and link. Copies and casts of one skull count once. Models tagged NoAI stay out.
- **How it is judged.** Every model is rendered from four sides and looked at before it teaches. The name is checked against the picture.
- **What it cannot do.** One scan is one animal, however many pictures are rendered from it. Species with a single scan do not show how much its skulls vary.
- **What comes out.** A table of species by number of skulls, beside the photographs we have, so that we see where 3D adds a species and where it only adds angles.
