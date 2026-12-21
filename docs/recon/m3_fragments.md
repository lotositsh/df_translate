# M3 recon: runtime-composed fragment families (class "fragment", 15,200 rows)

Source: build/en_source.tsv. Counts come from a first-match-wins regex bucketing (scratch script, not committed);
buckets are heuristic. Quotes show leading/trailing spaces.
Key finding: pure combat-verb/wound fragments are RARE here (about 18 + 7 + 4 rows). Most combat text is
probably emitted via full templates ("The X has bled to death." is already in patterns.tsv) or via sentence
builders outside this class. Fragments are dominated by dwarf personality/thought text, dialogue,
legends/history and tutorial/error prose.

## 1. Fragment families

| Family | Rows | Examples | Joins as |
|---|---|---|---|
| Personality / body description (unit description screen) | ~1,030 | `"has a narrow"`, `"is grounded in reality"`, `"is tiny and weak"`, `"believes that the time taken to master a skill is a horrible waste"`, `"doesn't respect a society that has settled into harmony without debate and strife"` | `{unit}` + 3sg clause; clauses chained with ", " / " and " / ". ". Build clauses: `has a very broad frame with very little fat on it` = [has a][adj][frame/body][with][adj][fat/muscle] |
| Thoughts / emotions (gerund / after-clause) | ~360 | `"feeling apathetic"`, `"being rescued"`, `"after being away from family"`, `"being tormented in nightmares by a dead sibling"`, `"being unable to find a priest to complain to"` | (guess) "recent thoughts" list: `[feeling/being/after]` + `[adj/participle]` + optional `[by/about/to {np}]` |
| Event / status verbs | ~410 | `" was claimed"`, `" was spotted sneaking around!"`, `" has arrived."`, `" has been abandoned."`, `" been knocked unconscious!"` | `{subject np}` (name inserted by game) + `" was/has been "` + participle + optional `" by {np}"` |
| Combat verbs (3sg) | ~18 | `"strikes "`, `" misses "`, `" charges at "`, `" shoots"`, `"scratches "` | `{attacker}` + verb + `{target}` + `" in the {bodypart}"` + `" with {weapon}"` + `"!"` (guess) |
| Combat results / tails | ~15 | `" and it is mostly cut away from the rest of the torso!"`, `" and the severed part sails off in an arc!"`, `" but the shot is blocked!"`, `", but it glances away!"`, `", but it passes right through!"` | Tail appended to a combat clause. Tissue text (bruise, tear) is NOT here apart from rare `"torn"`, `"dent.  "`. |
| Exclamation announcements | ~90 | `" has cooked a masterpiece!"`, `" is brawling under the influence!"`, `" has risen and is haunting the fortress!"`, `" caught in a pool of magma!"`, `" has drifted nearby!"` | `{unit/item np}` + tail |
| Possessive-built (`'s`) | ~130 | `"'s onslaught"`, `"'s location"`, `"'s mandate has ended."`, `"'s lack of possession of "` | `{np}` + `'s` + noun (legends, mandates, nobles) |
| Prepositional / conjunction glue | ~790 | `" as the current region."`, `"to beseech"`, `"by invocation of True Name"`, `"as a former slave of"` | Link between two names; ru needs case government |
| Item / artwork description | ~125 (+ part of NP bucket) | `"slab engraved"`, `"added masterful bands"`, `" exceptional prepared"`, `"encircled with bands of "`, `"menaces with spikes of "` | `[item]` + `[participle]` + `[quality adj]` + `[material np]` |
| Noun phrases (the/a/an ...) | ~1,760 | `"the treatment of plants"`, `"a skilled bard"`, `"a modest bard"`, `"the Astrolabe"`, `"the classification of alkali and acids"` | Complements of verb fragments: study topics, professions, ranks |
| Single words / modifiers | ~2,500 + ~820 trailing-space words | `"steward"`, `"banish"`, `"thrilled"`, `"mottled "`, `"unfavorable "` | Adjective/noun slots; adjective must agree with following noun |
| Dialogue / lyrics / legends | in "other" bucket | `"I saw "`, `"I give to you this fine beast, "`, `" will not go unanswered."`, `"  But my chosen, you are "` | Speech with embedded `{name}` slots |
| Tutorial, worldgen, error, debug prose | ~860 | `"You can prepare in advance with "`, `"The world generator is having trouble placing hills.  "`, `"Cannot link to "` | Sentences + embedded numbers/names; many end with two spaces. Low priority |
| Other | ~3,300 | `"chemistry:chemicals:aqua regia"`, `"mathematics:algebra:solving linear systems"`, `"Final mountain region count fails by "` | Scholar topic keys (colon-separated) and misc |

## 2. The 15 most promising M3 patterns (English patterns.tsv syntax)

Inferred from fragment shapes; exact join spacing/punctuation must be confirmed against real composed output. Ru side not written here.

1. `{1:np} has arrived.` from `" has arrived."` (subject from name row)
2. `{1:np} has been abandoned.` from `" has been abandoned."`
3. `{1:np} has been lost!` from `" has been lost!"`
4. `{1:np} has been knocked unconscious!` from `" been knocked unconscious!"` (guess: "has" is a separate fragment; verify)
5. `{1:np} has been stunned!` and `... stunned again!` from `" been stunned!"`, `" been stunned again!"`
6. `{1:np} has cooked a masterpiece!` from `" has cooked a masterpiece!"`
7. `{1:np} is brawling under the influence!` from `" is brawling under the influence!"`
8. `{1:np} was spotted sneaking around!` from `" was spotted sneaking around!"`
9. `{1:np} was seen being stolen!` from `" was seen being stolen!"`
10. `{1:np} has risen and is haunting the fortress!` from the same-named fragment
11. `{1:np} {2:any} {3:np}!` verb slot (strikes / misses / charges at / grabs / bites / attacks) from `"strikes "`, `" misses "`, `" charges at "`, `" attacks "`, `"bites "`; optional suffixes `" in the {4:np}"` (body part) and `" with {5:np}"` (weapon)
12. `{1:any}, but the shot is blocked!` / `{1:any}, but it glances away!` / `{1:any} and the severed part sails off in an arc!` combat tails (composable with 11)
13. `{1:np}'s mandate has ended.` / `{1:np}'s mandates have ended.` (plural variant)
14. Causes of death: `{1:np} was killed by {2:np}` / `{1:np} shot and killed {2:np}` / `{1:np} was taken by a fell mood.` from `" shot and killed "`, `"was killed by spikes"`, `"was taken by a fell mood"`
15. Unit description / thoughts: `{1:np} is {2:any}` (`"is tiny and weak"`, `"is grounded in reality"`) and `{1:np} feeling {2:any}` / `after being {2:any}` (largest family, ~1,400 rows)

Ranking basis: row counts and fortress-mode relevance only; there is no runtime log. Patterns 1-10 are exact strings (low risk); 11-12 are the highest-value combat log but need real composed samples.

## 3. Gender / number / animacy needs (Russian)

| Family | Needs | How the game might expose it |
|---|---|---|
| Event/status verbs (`was claimed`, `has arrived`, `been stunned`, `was spotted`) | Past tense agrees with subject gender/number: "прибыл/прибыла/прибыло/прибыли" | Object subjects: lexicon gender of the noun. Units: sex from caste (guess: unit sex field 0=female, 1=male, none for sexless) |
| Personality/body clauses (`is tiny and weak`) | Short adjectives agree with unit sex: "мал и слаб / мала и слаба" | Guess: same unit sex; sibling pronoun rows ("he/she/it", `" looks "`) may leak it |
| Thoughts (`feeling apathetic`, `being rescued`) | "чувствовал/чувствовала", "был спасён/спасена" | Thought always concerns one unit, so sex is engine-side (guess) |
| Death causes (`was killed by`, `shot and killed`) | "убит/убита/убиты", animate accusative of the victim | Victim sex/number (guess) |
| Combat verbs (present tense) | No past tense; gender needed only for "his/her/its" in weapon/part text | Attacker caste sex (guess); "it" for sexless |
| Possessive `'s` | Genitive of the owner | `{1:gen}` in the pattern |
| Adjective + noun pairs (`"fine"`, `"masterful"`, trailing-space modifiers) | Gender/number/case of the following noun | Matched as one composed string with the noun from the M2 lexicon |

Caveat: fragments have lost their join context, so patterns must be validated against captured composed strings.
