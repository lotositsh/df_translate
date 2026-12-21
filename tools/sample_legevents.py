"""H7 corpus: legends event sentences per exe event function (work/h7_funcs.txt maps every history verb piece of
work/history_pieces.txt to the functions that use it; work/h7_fstrings.txt has each function's literals in code order).
Each SHAPES entry is one function: its sentence shapes written from the literal order, [a|b] = every alternative.
Slots: {H} {H2} historical figure with race ("the dwarf Urist Tunom"), {N} bare figure name, {E} {E2} entity, {S} {S2} site,
{A} artifact, {I} item, {M} material, {P} body part, {W} written work. Names from a legends XML.
Replaces the old plain-frame sampler ("In 125, X <piece> Y."), which gave shapes the game never prints.
Shapes the literal order leaves open (joiners of 0xb84174, 0xb84a50) are the likeliest reading; LIVE_CHECK.md lists them.
Writes work/legends_verbs.txt (a corpus of tools/corpus_sweep.py)."""
import itertools, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
xml = open(os.path.join(ROOT, "work", "region2-00100-01-01-legends.xml"), encoding="cp437").read()
title = lambda s: " ".join(w if w in ("of", "the", "and", "in") and i else w.capitalize() for i, w in enumerate(s.split()))
hfs = [title(n) for n in re.findall(r"<historical_figure>\s*<id>\d+</id>\s*<name>([^<]+)</name>", xml) if len(n.split()) == 2]
ents = [title(n) for n in re.findall(r"<entity>\s*<id>\d+</id>\s*<name>([^<]+)", xml) if n.startswith("the ")]
sites = [title(s) for s in re.findall(r"<site>\s*<id>\d+</id>\s*<type>[^<]*</type>\s*<name>([^<]+)", xml)]
structs = ["The Plot of Crabs", "The Putrid Fortress", "The Vile Mushroom", "The Festive Prank", "The Bulbous Palace"]
arts = [title(s) for s in re.findall(r"<artifact>\s*<id>\d+</id>\s*<name>([^<]+)", xml)]
works = sorted(set(re.findall(r"<title>([^<]+)", xml)))
assert hfs and ents and sites and arts and works, (len(hfs), len(ents), len(sites), len(arts), len(works))
RACES = ("dwarf", "elf", "human", "goblin", "kobold", "giantess", "troll", "panda devil", "dragon", "bronze colossus")
ITEMS = ("iron battle axe", "copper cabinet", "oak door", "silver crown", "steel short sword", "granite statue",
         "pig tail sock", "gold ring")
MATS = ("iron", "copper", "oak", "silver", "granite", "bone")
PARTS = ("left eye", "right hand", "upper lip", "left ear", "nose", "right foot")
DATES = ("In 125, ", "In the early spring of 12, ", "In the midwinter of 230, ", "In a time before time, ")
B = "a masterful "
SHAPES = {
    "0xb796a0 relationships": [
        "{H} and {H2} became childhood friends.",
        "{H} and {H2} cemented a bond of friendship amidst the horror of combat.",
        "{H} became infatuated with {H2}.",
        "{H} was bent toward supernatural vengeance upon {H2}.",
        "{H} held a deep hatred of {H2}[| due to persecution| due to religious persecution].",
        "{H} formed a grudge against {H2}[| over the latter's romantic relationship].",
        "{H} and {H2} [became lovers|broke up|developed an athletic rivalry|developed a business rivalry].",
        "{H} and {H2} became friends[| due to a shared scholarly interest| due to a shared artistic interest].",
        "{H} and {H2} become friends over a shared love of athletics.",
        "{H} recognized {H2} as a capable and connected lieutenant with more autonomy to act on plots in the web of intrigue."],
    "0xb7a080 masterpiece construction": ["{H} constructed a masterful [bridge|wall] for {E} at {S}."],
    "0xb7a2fe masterpiece item": ["{H} created a masterful {I} for {E} at {S}."],
    "0xb7a9e0 masterpiece improvement": [
        "{H} [added a masterful image|added a masterful covering|added masterful rings|added masterful bands|added masterful "
        "spikes|added a masterful chain|added masterful thread|wove a masterful sewn image|created a masterful illustration|"
        "attached a masterful instrument piece|added masterful coloration|made a masterful improvement] to a {I} for {E} at {S}.",
        "{H} masterfully wrote {W} in {N}'s {I} for {E} at {S}."],
    "0xb7b3a0 masterpiece engraving": ["{H} created a masterful engraving for {E} at {S}."],
    "0xb7b5b0 masterpiece lost": [
        "{H} destroyed the masterful {I} created by {H2} for {E} at {S}.",
        "{H} destroyed the masterful engraving created by {H2} for {E} at {S}.",
        "{H} destroyed a masterpiece.",
        "the masterful {I} created by {H2} for {E} at {S} was destroyed[ by melting| by magma| during fortification carving|"
        " during mining| by falling debris| by growing vegetation].",
        "the masterful {I} created by {H2} for {E} at {S} was destroyed by {H}."],
    "0xb7ceb0/0xb7d840 attacks": [
        "{E} attacked {E2} at {S}. {H} led the attack[|, and the defenders were led by {H2}].",
        "{E} attacked {E2} of {E} at {S}. {H} led the attack.  The defenders were led by {H2}.",
        "{E} attacked {E2} in {S}. {H} led the attack. {E} were hired as scouts by the attackers.",
        "{E} attacked {E2} in {S}. {H} led the attack.  The defenders hired {E} as scouts."],
    "0xb7d3e0 fled": ["{E} fled {S}."],
    "0xb7dc60/0xb7de90 site taken": [
        "{E} defeated {E2} of {E} and destroyed {S}.",
        "{E} defeated {E2} and [pillaged|raided] {S}.",
        "{E} [looted treasure and seized livestock from|stole treasure and livestock from|looted treasure from|stole treasure "
        "from|seized livestock from|stole livestock from] {S}."],
    "0xb7f8b0 attacked": ["{E} attacked {E2} of {E} at {S}."],
    "0xb7fac0 abandoned": ["{E} abandoned the settlement of {S}.", "{E} and {E2} abandoned their settlement of {S}.",
                           "{S} withered."],
    "0xb7fe40 criminal": ["{E} moved to {S}.", "{E} became the primary criminal organization in {S}."],
    "0xb80350 incorporated": ["{E} fully incorporated into {E2}.", "{E} began operating at the direction of {E2} at {S}.",
                              "{E} began operating at the direction of {E2} at {S} under the leadership of {H}."],
    "0xb80f40/0xb816d0 building": ["{E} of {E2} [rebuilt|constructed] {A} in {S}.", "{E} of {E2} founded {S}.",
                                   "{E} of {E2} [created|constructed] {A} for {E}."],
    "0xb81250 razed": ["{E} razed {S}."],
    "0xb82140 insurrection": ["{S}, an insurrection against {E}, began in {S2}."],
    "0xb82840 devoured": ["{H} devoured {H2} in {S}.", "{H} devoured a dwarf of {E} in {S}."],
    "0xb82f5b body part": ["{H}'s {P} was [burned out|torn off|ripped off|stabbed out|slashed off|broken away|smashed] by {H2}[| as a means of torture]."],
    "0xb83e1b journeys": ["{H} [escaped from|returned to|made a journey to] {S}.", "{H} made a journey to unknown lands."],
    "0xb84174 tactics": [
        "{H} outmatched {H2} with a cunning plan.",
        "{H} entirely outwitted {H2}.", "{H} outmanuevered {H2}.",
        "the forces were arrayed, and {H} [made an outright foolish plan|unrolled a brilliant tactical plan|made a poor plan|"
        "put forth a sound plan|blundered terribly|hatched a stunning strategy|used poor tactics|used good tactics], but {H2}"
        " [made a poor plan|used good tactics]."],
    "0xb84a50 battle": [
        "{E}, [brilliantly led|ably led|led|poorly led] by {H}, clashed with {E2} in {S}."],
    "0xb85b98 trips": ["{H} could not meet with their diplomatic target as there were no suitable representatives.",
                       "{H} [performed horrible experiments|caroused] in {S}.",
                       "{H} purchased [masterwork|exceptional|superior quality|finely-crafted|well-crafted] equipment in {S}."],
    "0xb86990 fights": [
        "{H} [attacked|surprised|ambushed|happened upon|cornered|confronted|got into a brawl with] {H2} in {S}.",
        "{H} fought with and subdued {H2} in {S}.",
        "{H} attacked {H2} in {S}. {H2} was forced to make a hasty escape.",
        "{H} attacked {H2} in {S}. {H2} was forced to retreat from {S}.",
        "{H} attacked {H2}. {H} eventually prevailed and {H2} was forced to make a hasty escape.",
        "{H} attacked {H2}. {H2} managed to escape from {H}'s onslaught.",
        "{H} fought with {H2}.  While defeated, the latter escaped unscathed."],
    "0xb871c0 discovery": ["{H} [independently discovered|was the very first to discover] discourse on the nature of time."],
    "0xb87c60 dreams": ["{H} became obsessed with his own mortality and sought to extend his life by any means.",
                        "{H} became obsessed with her own mortality and sought to extend her life by any means.",
                        "{H} became obsessed with an inscrutable goal.", "{H} came to desire to rule the world.",
                        "{H} began dreaming of [starting a family|bringing peace to the world|attaining rank in society]."],
    "0xb88020 undead": ["{H} was [brought back from the dead|disturbed from eternal rest] by {H2}[| as a murderous ghost| as a restless haunt] in {S}.",
                        "{H} came back from the dead[| once more, this time as a moaning spirit]."],
    "0xb88530 deaths": [
        "{H} burned {H2} [in dragon fire|to death] in {S}.",
        "{H} shot and killed {H2} with {T} in {S}.",
        "{H} mortally wounded {H2}, who bled to death.",
        "{H} [hacked {H2} to pieces|executed {H2}|beheaded {H2}|crucified {H2}|buried {H2} alive|drowned {H2}|fed {H2} to beasts|"
        "struck down {H2}|slaughtered {H2}|drained {H2} of blood|murdered {H2}] in {S}.",
        "{H} threw {H2} [against an obstacle, causing immediate death|into a pit of spikes].",
        "{H} scared {H2} to death.",
        "{H} [died in the heat|was encased in cooling lava|was encased in ice|froze to death|died in a cage|fell into a deep chasm|"
        "died of old age|died in the dark|starved to death|died of thirst|drowned|burned up in magma|died after colliding with an obstacle] in {S}.",
        "{H} was [beheaded|banished] by {H2} in {S}."],
    "0xb8d010 abduction": ["{H} abducted {H2} from {S}.", "{H} was abducted from {S} by {H2}."],
    "0xb8d320 jobs": ["{H} [became a scout|began hunting great beasts].",
                      "{H} decided to become a [baby-snatcher|mercenary|thief], operating out of {S}.",
                      "{H} decided to become a thief, operating around {S}."],
    "0xb8dde0 burial": ["{H} [was discarded in|was buried in|was entombed in] {S}.", "{H} arose from {S}."],
    "0xb8e226 apprentice": ["{H} was denied an apprenticeship under {H2} in {S}."],
    "0xb8ea80 moods": ["{H} [was taken by a fey mood|withdrew from society|was possessed|began to skulk and brood|was taken by a "
                       "fell mood|was striken by melancholy|became crazed|went berserk|stopped responding to the outside world] in {S}."],
    "0xb8ee90 travel": ["{H} [visited|departed to|fled into|settled in|fled to] {S}.", "{H} began wandering the area around {S}."],
    "0xb8f3e0/0xb8f7f0 links": [
        "{H} [became romantically involved with|became the master of|became the owner of|became the former spouse of|became "
        "the deceased spouse of|became the parent of|became the pet of|was no longer imprisoned by|began worshipping|lost faith in] {H2}."],
    "0xb8fb90/0xb8fd70 sites": ["{H} [ruled from|took up residence in|was imprisoned in|escaped from|started working at] {T} of {E} in {S}.",
                                "{H} took up residence in {S}."],
    "0xb91b75 coup": ["  The support of {H} and {H2} was crucial to the coup.", "  The support of {H} was crucial to the coup."],
    "0xb9362b persecution": [
        "{H} was expelled[| with a thousand or more others| with dozens of others| with some others].",
        "{H} and {H2} were expelled.", "  Dozens of people were expelled.", "  Several people were expelled.",
        "  Most property was confiscated.", "  Several major structures were destroyed.", "  {A} was destroyed."],
    "0xb943a0 ransom": ["{H} ransomed {H2} to {E}.", "{H2} was sent to {S}."],
    "0xb94b20 arrests": ["{H} was [recognized and arrested|arrested] by {E}."],
    "0xb94e35 interrogation": ["{H} refused to reveal anything and was released.", "{H} was released."],
    "0xb96720 slavery": ["{H} was [enslaved|imprisoned] by {E}.", "{H} became a slave of {E}."],
    "0xb96d54 left": ["{H} [left the service of|made peace with|was brought to the justice of|escaped from the slavery of|escaped "
                      "from the prisons of|stopped working for] {E}."],
    "0xb98e30 contact": ["{E} made contact with {E2} at {S}."],
    "0xb99820/0xb9a3e0 treaties": ["{A} proposed by {E} was [rejected|accepted] by {E2} at {S}."],
    "0xb9afc0 dispute": ["{E} and {E2} became embroiled in a dispute over [territory|water rights|livestock ownership]."],
    "0xb9b310 peace": ["{E} accepted an offer of peace from {E2} at {S}."],
    "0xb9cb30/0xb9ce50 fortune": ["{H} [made a fortune|lost a fortune|broke even] gambling in {S}.",
                                  "{H} lost a fortune gambling in {S} and went into debt."],
    "0xb9f290 trade": ["merchants from {E} visited {E2} at {S}.", "merchants from {E} visited {E2} at {S} and suffered great hardships."],
    "0xb9f690.. artifacts": [
        "{A} was hidden in {S} by {H}.", "{A} was stored in {S} by {H}.", "{A} was acquired in {S} by {H}.",
        "{A} was [inherited|offered] by {H}.", "{A} was [sanctified|claimed|made a family heirloom] by {H}.",
        "{A} was lost in {S}.", "{A} was found in {S} by {H}.", "{A} was destroyed by {H} in {S}.",
        "{A} was [stolen|recovered|looted|confiscated] from {S} by {H}.",
        "{A} was recovered by {H} from {S}.", "{A} was dropped by {H} in {S}.",
        "{H} made a copy of the original {A} from {S}.", "{A} received its name in {S} from {H}."],
    "0xba0700.. forms": ["{W}, a [poetic|musical|dance] form, was created by {H} in {S}.",
                         "{W}, a work, was authored by {H} in {S}."],
    "0xba3810.. performances": ["{E} held [a performance|a story recital|a poetry recital|a concert|a dance] in {S}.",
                                "{E} held a [procession|ceremony] in {S}.", "{H} was the victor."],
    "0xba6b70 descriptions": ["{N} was a legendary dragon.", "{E} were a population within {E2}."],
    "0xd5e9f0 wars": ["{A} was waged by {E} on {E2}."],
    "0xd616d0 ages": ["The Age of Dragons was a time when living gods and mighty beasts still held sway."],
}
pools = {"H": [f"the {RACES[i % len(RACES)]} {n}" for i, n in enumerate(hfs[:97])], "N": hfs[100:197], "E": ents[:31],
         "S": sites[:43], "A": arts[:37], "I": ITEMS, "M": MATS, "P": PARTS, "W": works[:29], "T": structs}
pools["H2"], pools["E2"], pools["S2"] = pools["H"][40:], pools["E"][10:], pools["S"][20:]
out, src, k = [], [], 0
for key, shapes in SHAPES.items():
    for sh in shapes:
        parts = re.split(r"(\[[^\]]*\])", sh)
        alts = [p[1:-1].split("|") if p.startswith("[") else [p] for p in parts]
        for combo in itertools.product(*alts):
            for rep in range(2):
                k += 1
                t = "".join(combo)
                if t.startswith("  "):  # a follow-up sentence after an event sentence
                    t = "the dwarf Urist Tunom became the king of {E}." + t
                t = DATES[k % len(DATES)] + t
                src.append(t)
                s = re.sub(r"\{(\w+)\}", lambda m: pools[m.group(1)][(k * 7 + len(m.group(1))) % len(pools[m.group(1)])], t)
                # a sentence after the first starts with a capital ("... at S. The elf X led the attack.")
                out.append(re.sub(r"([.!?] +)([a-z])", lambda m: m.group(1) + m.group(2).upper(), s))
open(os.path.join(ROOT, "work", "legends_verbs.txt"), "w", encoding="utf-8").write("\n".join(dict.fromkeys(out)) + "\n")
open(os.path.join(ROOT, "build", "legends_verbs_src.tsv"), "w", encoding="utf-8").write(
    "".join(o + chr(9) + t + chr(10) for o, t in zip(out, src)))  # line -> its shape, for grouping misses
print(len(set(out)), "lines,", len(SHAPES), "functions")
