"""Words for a skull and for the animals we name, in the languages people caption photographs in."""

SKULL = (
    r"\bskulls?\b|\bcrani(um|a|al)\b|sch[äa]e?del|\bcr[âa]nes? (de|d'|du)|czaszk|череп|\blebk[ay]\b|kranie|kranium|"
    r"\bschedel|cr[áa]neo|\bcranio\b|\bteschio\b|koponya|\bskalle|\bkallo\b|\bcr[âa]nio\b|头骨|頭骨"
)
# One group a name. The first word that matches names the picture later, so narrow names come first.
NAMES = {
    "Mustela erminea": r"\bstoats?\b|\bermines?\b|mustela erminea|\bhermelin|hermine|hermelijn|gronostaj|r[øo]yskatt|k[äa]rpp[äa]|горноста|armi[ñn]o|ermellino|hranostaj",
    "Neogale frenata": r"long[- ]tailed weasel|(mustela|neogale) frenata",
    "Mustela nivalis": r"\b(least |common |european )?weasels?\b|mustela nivalis|mauswiesel|\bwiesel\b|\bwezel|belette|\bsm[åa]vessla|\bbrud\b|sn[øo]mus|[łl]asica|ласк[аи]|comadreja|donnola|lasice|kol[čc]ava",
    "Mustela putorius": r"\bpolecats?\b|\bferrets?\b|mustela putorius|mustela furo|\biltis|\bilder\b|bunzing|putois|tch[óo]rz|хор[её]?к|\bhur[óo]n\b|\btur[óo]n\b|puzzola|tcho[řr]",
    "Martes foina": r"(stone|beech|house) martens?|martes foina|steinmarder|steenmarter|\bfouine|husm[åa]r|kuna domowa|\bfaina\b",
    "Martes martes": r"pine martens?|martes martes|baummarder|boommarter|\bmartre\b|skovm[åa]r|\bm[åa]rd\b|kuna le[śs]na|\bmartens?\b|martes americana",
    "Neogale vison": r"\bminks?\b|neovison|mustela vison|neogale vison|\bvison\b",
    "Sciurus vulgaris": r"(red|eurasian|european) squirrels?|sciurus vulgaris|eichh[öo]rnchen|eekhoorn|[ée]cureuil|\begern\b|\bekorre|wiewi[óo]rk|белк[аи]|\bardilla|scoiattolo|\borava\b",
    "Sciurus carolinensis": r"\bsquirrels?\b|sciurus",
    "Talpa europaea": r"\bmoles?\b|\btalpa\b|maulwurf|\bmol(len)?schedel|\btaupe\b|muldvarp|mullvad|\bkret(a)?\b|крот|\btopo\b|\bkrtek|scalopus",
    "Erinaceus europaeus": r"\bhedgehogs?\b|erinaceus|\bigel|\begel(s|schedel)?\b|h[ée]risson|pindsvin|igelkott|piggsvin|\bje[żz]a?\b|ежа? |\berizo\b|\briccio\b|\bje[žz]ek",
    "Chiroptera": r"\bbats?\b|myotis|plecotus|pipistrell|chiroptera|fledermaus|vleermuis|chauve-souris|flagermus|fladdermus|nietoperz|murci[ée]lago|pipistrello|netop[ýy]r|rhinolophus|nyctalus|eptesicus",
    "Nyctereutes procyonoides": r"raccoon dogs?|racoon dogs?|nyctereutes|marderhund|m[åa]rhund|tanuki",
    "Vulpes vulpes": r"\bfox(es)?\b|vulpes|\bfuchs|\bvos(sen)?schedel|\brenard\b|r[æa]v\b|r[äa]v\b|\blis(a)?\b|лис[аы]|\bzorro\b|\bvolpe\b",
    "Meles meles": r"\bbadgers?\b|meles meles|\bdachs|\bdas(sen)?schedel|blaireau|gr[æa]vling|borsuk|барсук|tej[óo]n|\btasso\b",
    "Lutra lutra": r"\botters?\b|lutra|fischotter|\bloutre\b|\bodder\b|\boter\b|wydr[ay]|выдр[аы]|nutria",
    "Phoca vitulina": r"\bseals?\b|phoca|halichoerus|\bseehund|robben?sch|zeehond|\bphoque\b",
    "Castor fiber": r"\bbeavers?\b|castor (fiber|canadensis)|\bbiber|b[æa]ver\b|\bbobr|\bbobra\b|\bcastor\b",
    "Ondatra zibethicus": r"musk ?rats?|ondatra|bisamratte?|muskusrat|bisamrotte|pi[żz]mak",
    "Rattus norvegicus": r"\brats?\b|rattus|\bratte|\brotte\b",
    "Lepus europaeus": r"\bhares?\b|\blepus\b|feldhase|\bhaas\b|\bli[èe]vre\b|\bhare(kranie|skalle)",
    "Oryctolagus cuniculus": r"\brabbits?\b|oryctolagus|kaninchen|\bkonijn|\blapin\b|\bkanin",
    "Capreolus capreolus": r"\broe ?deer|\broe ?bucks?|capreolus|\breh(bock|sch)|\bchevreuil|r[åa]dyr|r[åa]bukk",
    "Cervus elaphus": r"\bred deer|cervus elaphus|\brothirsch|kronhjort|\bcerf\b|\bstags?\b",
    "Alces alces": r"\bmoose\b|alces alces|\belch|\belgkranie|älg(kran|skal)",
    "Sus scrofa": r"\bboars?\b|sus scrofa|wildschwein|sanglier|vildsvin|everzwijn|\bdzik|javelina|\bpigs?\b|\bhogs?\b",
    "Felis catus": r"\bcats?\b|felis|\bkatzen?sch|\bkatten?sch|\bbobcat|\blynx",
    "Canis familiaris": r"\bdogs?\b|canis|\bhundesch|\bwol(f|ves)\b|\bcoyotes?\b|\bjackal",
    "Capra hircus": r"\bgoats?\b|capra hircus|ziegen?sch|\bgeiten?sch|ch[èe]vre",
    "Ovis aries": r"\bsheep\b|\brams?\b|ovis aries|\bschafs?sch|\bmouton\b|\blambs?\b",
    "Bos taurus": r"\bcows?\b|\bcattle\b|\bbos taurus|\bbulls?\b|\bsteers?\b|longhorn|\brindersch|\bkuhsch",
    "Equus caballus": r"\bhorses?\b|equus|\bpferdesch|\bpaardensch|\bcheval\b",
    "mammal": r"mustel|\banimals? skulls?|carnivor[ea]|\bmammal|\brodents?\b|\bshrews?\b|\bvoles?\b|raccoon|opossum|skunk|vulture culture|bone collect|insectivor",
}
ANIMAL = "|".join(NAMES.values())
