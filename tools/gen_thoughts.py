"""Thoughts tab: "He felt love as he was caught up in a new romance." -> «Он испытал любовь, увлёкшись новым романом.»
Inputs: data/thoughts/emotions.tsv (word the game prints, wiki name, Russian accusative),
data/thoughts/circumstances.tsv (DFHack captions: English with [placeholders], ru masculine, ru feminine) and
data/thoughts/circumstances_extra.tsv (circumstances the game composes itself, same columns).
Outputs: data/m1/sd_thoughts.tsv (tables @emo, @circ_m, @circ_f) and data/patterns_thoughts.tsv."""
import os
import re

root = os.path.join(os.path.dirname(__file__), "..")


def rows(name):
    for line in open(os.path.join(root, "data", "thoughts", name), encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if f and f[0] and not f[0].startswith("#"):
            yield f + [""] * 3


# placeholders that hold a name: shown as is, no case
NAMES = {"somebody", "deity", "entity", "site", "book", "relative", "relation", "poetic form", "musical form",
         "dance form", "topic", "value", "syndrome", "interaction", "multiple"}
# placeholders that hold a game phrase ("after being unable to [meet]" = find a hammer): translated, no case
PHRASES = {"meet", "varying", "skill", "research"}  # research topics: "the nature of time" -> природа времени
# relations the game puts where a caption has [somebody]: genitive and instrumental
REL = {"an acquaintance": {"gen": "знакомого", "ins": "знакомым"}, "a friend": {"gen": "друга", "ins": "другом"},
       "a family member": {"gen": "родственника", "ins": "родственником"}, "the spouse": {"gen": "супруга", "ins": "супругом"},
       "a lover": {"gen": "возлюбленного", "ins": "возлюбленным"}, "a sibling": {"gen": "брата или сестры", "ins": "братом или сестрой"},
       "a child": {"gen": "ребёнка", "ins": "ребёнком"}, "mother": {"gen": "матери", "ins": "матерью"},
       "father": {"gen": "отца", "ins": "отцом"}, "somebody": {"gen": "кого-то", "ins": "кем-то"},
       "a stranger": {"gen": "незнакомца", "ins": "незнакомцем"}, "a pet": {"gen": "питомца", "ins": "питомцем"}}
# placeholders the exe fills from a fixed list of pieces (func 0xe44340: "a legendary dining room", "a fine dish",
# "putting on a" + " superior" + " item"): named tables, Russian in the case the caption needs
QUAL = [("legendary", "легендарный"), ("fantastic", "потрясающий"), ("great", "отличный"), ("very good", "очень хороший"),
        ("good", "хороший"), ("horribly substandard", "отвратительно убогий"), ("horrible", "ужасный"),
        ("awful", "скверный"), ("very poor", "очень плохой"), ("poor", "плохой")]


def fem(adj, case):
    """feminine adjective in the prepositional ("в хорошей") or accusative ("хорошую") case: the last word changes"""
    head, _, w = adj.rpartition(" ")
    if case == "prep":
        w = w[:-2] + ("ей" if w.endswith("ий") and w[-3] not in "гкх" else "ой")
    else:
        w = w[:-2] + "ую"
    return (head + " " if head else "") + w


def art(q):
    return ("an " if q[0] in "aeiou" else "a ") + q


TABLE_SLOTS = {"dining room": "@q_dining", "bedroom": "@q_bedroom", "setting": "@q_setting", "tomb quality": "@q_tomb",
               "meal": "@q_meal", "drink": "@q_drink", "item": "@q_item"}
Q_TABLES = [f"@q_dining:{art(q)} dining room	{fem(r, 'prep')} столовой" for q, r in QUAL]
Q_TABLES += [f"@q_bedroom:{art(q)} bedroom	{fem(r, 'prep')} спальне" for q, r in QUAL]
Q_TABLES += ["@q_bedroom:a bedroom like a personal palace	спальне, подобной личному дворцу",
             "@q_setting:a setting worthy of legends	обстановке, достойной легенд"]
Q_TABLES += [f"@q_setting:{art(q)} setting	{fem(r, 'prep')} обстановке" for q, r in QUAL[1:]]
Q_TABLES += [f"@q_tomb:{art(q)}	{fem(r, 'acc')}" for q, r in QUAL]
Q_TABLES += [f"@q_meal:{en}	{ru}" for en, ru in (
    ("a legendary meal", "легендарная трапеза"), ("a truly decadent dish", "поистине роскошное блюдо"),
    ("a wonderful dish", "чудесное блюдо"), ("a fine dish", "добротное блюдо"), ("a pretty decent meal", "вполне приличная еда"))]
Q_TABLES += [f"@q_drink:{en}	{ru}" for en, ru in (
    ("a drink", "напиток"), ("a pretty decent drink", "вполне приличный напиток"), ("a fine drink", "добротный напиток"),
    ("a wonderful drink", "чудесный напиток"), ("a truly decadent drink", "поистине роскошный напиток"),
    ("a legendary drink", "легендарный напиток"))]
Q_TABLES += [f"@q_item:{en}	{ru}" for en, ru in (
    ("a truly splendid item", "поистине великолепный предмет"), ("an exceptional item", "исключительный предмет"),
    ("a superior item", "превосходный предмет"), ("a finely-crafted item", "тонко сделанный предмет"),
    ("a well-crafted item", "хорошо сделанный предмет"))]
assert fem("отвратительно убогий", "prep") == "отвратительно убогой" and fem("хороший", "prep") == "хорошей"
assert fem("плохой", "acc") == "плохую" and fem("потрясающий", "prep") == "потрясающей"

PRON = {"m": ("He", "he", "his", "Он", "испытал"), "f": ("She", "she", "her", "Она", "испытала")}


def joined(ru):
    """Russian circumstance as it follows the emotion: a participle phrase brings its comma, the rest a space."""
    ru = ru.strip()
    # a participle phrase (беседуя, увлёкшись, проведя) is set off by a comma even if the translator forgot it
    if not ru.startswith(",") and re.match(r"\w{3,}(я|ясь|вшись|в|вши)\b", ru):
        ru = ", " + ru
    return ru if ru.startswith(",") else " " + ru


assert joined("беседуя с другом") == ", беседуя с другом" and joined("после сна") == " после сна"

def verbs(felt):
    """The game's verb before the emotion: "felt love", "feels love", and for adjective emotions "was annoyed",
    "is annoyed". Russian says испытал(а) / испытывает either way."""
    # grieved/grieves and raged/rages are verbs of their own (exe 0x1a7220 lists both tenses, no auxiliary):
    # "He grieved after ..." -> «Он испытал горе после ...»
    return (("felt {1:@emo}", felt), ("feels {1:@emo}", "испытывает"), ("was {1:@emo}", felt),
            ("is {1:@emo}", "испытывает"), ("{1:@emov_past}", felt), ("{1:@emov_now}", "испытывает"))


# a memory names the event without its preposition: "remembering  a new romance" (caption "as [he] was
# caught up in a new romance"), "dwelling upon  having a drink ..." (caption "after having a drink ...")
MEM_PREFIX = re.compile(r"^(as \[he\] was caught up in |after |when |while |upon |during |due to |at |near )")

dict_rows = ["# generated by tools/gen_thoughts.py: do not edit by hand"]
dict_rows += Q_TABLES
pats = ["# generated by tools/gen_thoughts.py: do not edit by hand"]
# exact circumstances (tables) first: they win over the patterns with slots below
for g in ("m", "f"):
    P, p, poss, R, felt = PRON[g]
    for verb_en, verb_ru in verbs(felt):
        pats.append(f"{P} {verb_en} {{2:@circ_{g}}}.\t{R} {verb_ru} {{1}}{{2}}.")
        pats.append(f"{P} {verb_en}.\t{R} {verb_ru} {{1}}.")
    # "She didn't feel anything due to inebriation." -> «Она ничего не почувствовала из-за опьянения.»
    pats.append(f"{P} didn't feel anything {{1:@circ_{g}}}.\t{R} ничего не почувствовал{'а' if g == 'f' else ''}{{1}}.")
    pats.append(f"{P} doesn't feel anything {{1:@circ_{g}}}.\t{R} ничего не чувствует{{1}}.")

def nominative(acc):
    """The nominative of an emotion noun phrase given in the accusative (feminine -у/-ю, adjective -ую)."""
    out = []
    for w in acc.split(" "):
        out.append(w[:-2] + "ая" if w.endswith("ую") else w[:-1] + "я" if w.endswith("ю") else w[:-1] + "а" if w.endswith("у") else w)
    return " ".join(out)


for word, noun, acc, *_ in rows("emotions.tsv"):
    if acc.strip():
        dict_rows.append(f"@emo:{word.strip()}\t{acc.split(',')[0].strip()}")
        # W15 (live6_unit_memories): the memory tab names the emotion by its noun ("Fondness remembering  ...")
        if noun.strip():
            nom = nominative(acc.split(',')[0].strip())
            dict_rows.append(f"@emonoun:{noun.strip()}\t{nom[:1].upper() + nom[1:]}")
        if word.strip() in ("grieved", "raged", "grieves", "rages"):
            tense = "past" if word.strip().endswith("ed") else "now"
            dict_rows.append(f"@emov_{tense}:{word.strip()}\t{acc.split(',')[0].strip()}")

for en, ru_m, ru_f, *_ in list(rows("circumstances.tsv")) + list(rows("circumstances_extra.tsv")):
    # "[quality] [building]" and the like name one thing: one noun-phrase slot
    en = re.sub(r"\[(?:a )?quality\] \[(\w+)\]", r"[\1]", en)
    ru_m, ru_f = (re.sub(r"\{1:(\w+)\} \{2:\w+\}", r"{1:\1}", r) for r in (ru_m, ru_f))
    slots = [h for h in re.findall(r"\[([a-z /]+)\]", en) if h not in ("he", "his")]
    for g, ru in (("m", ru_m), ("f", ru_f)):
        P, p, poss, R, felt = PRON[g]
        if not slots:
            dict_rows.append(f"@circ_{g}:{en.replace('[he]', p).replace('[his]', poss)}\t{joined(ru)}")
            continue
        # [somebody] is a name or a relation ("with an acquaintance"): the relations are table rows of their own
        if slots == ["somebody"]:
            case = "ins" if re.search(r"\bс \{1\}", ru) else "gen"
            for rel_en, forms in REL.items():
                dict_rows.append(f"@circ_{g}:{en.replace('[somebody]', rel_en).replace('[he]', p).replace('[his]', poss)}"
                                 f"\t{joined(re.sub(r'\bс (?=[зсшж][^аеёиоуыэюя])', 'со ', ru.replace('{1}', forms[case])))}")
        # a circumstance with game words in it: a pattern of its own; slot n becomes n+1 (slot 1 is the emotion)
        k, kinds = [1], {}

        def slot(m):
            k[0] += 1
            kinds[k[0]] = (TABLE_SLOTS.get(m.group(1)) or "any" if m.group(1) in NAMES or m.group(1) in TABLE_SLOTS
                           else "tr" if m.group(1) in PHRASES else "np")
            return f"{{{k[0]}:{kinds[k[0]]}}}"

        en_pat = re.sub(r"\[([a-z /]+)\]", lambda m: m.group(0) if m.group(1) in ("he", "his") else slot(m), en)
        en_pat = en_pat.replace("[he]", p).replace("[his]", poss)
        # only noun-phrase slots decline: a case put on a name or a phrase slot is dropped
        ru_pat = re.sub(r"\{(\d)(:\w+)?\}", lambda m: f"{{{int(m.group(1)) + 1}"
                        f"{(m.group(2) or '') if kinds.get(int(m.group(1)) + 1) == 'np' else ''}}}", joined(ru))
        for verb_en, verb_ru in verbs(felt):
            pats.append(f"{P} {verb_en} {en_pat}.\t{R} {verb_ru} {{1}}{ru_pat}.")
        # "She didn't feel anything after seeing a kea's dead body." (live 2026-12-01): no emotion, slot 1 unused
        pats.append(f"{P} didn't feel anything {en_pat}.\t{R} ничего не почувствовал{'а' if g == 'f' else ''}{ru_pat}.")
        pats.append(f"{P} doesn't feel anything {en_pat}.\t{R} ничего не чувствует{ru_pat}.")

# memories: "She felt fondness remembering  talking with a friend." (the game puts two spaces after the verb)
# -> «Она испытала нежность, вспоминая беседу с другом.»; the event is a noun phrase in the accusative
MEM = {"remembering": "вспоминая", "dwelling upon": "вновь и вновь вспоминая", "reliving": "заново переживая"}
for en_v, ru_v in MEM.items():
    dict_rows.append(f"@memverb:{en_v}\t{ru_v}")  # lets the color of the verb find its Russian
# a personal value changed by an event (exe 0xe3c780: "a turn-around after ", "a strengthening after ", "less extreme
# after ", "due to " + event + " in " + year), in parentheses after the value; text.rs noted_item reads it as "m:" or
# "f:" + the note (the event takes the gender of the line): "(due to becoming a parent in 251)"
NOTE_KINDS = [("after", "после события:"), ("due to", "под влиянием события:"), ("a turn-around after", "перелом после события:"),
              ("a strengthening after", "усиление после события:"), ("less extreme after", "смягчение после события:")]
for g in ("m", "f"):
    for k_en, k_ru in NOTE_KINDS:
        pats.append(f"{g}:{k_en} {{1:@mem_{g}}} in {{2:num}}\t{k_ru} {{1}}, {{2}} г.")
mem_path = os.path.join(root, "data", "thoughts", "memories.tsv")
for en, mem_m, mem_f, *_ in (rows("memories.tsv") if os.path.exists(mem_path) else []):
    en = re.sub(r"\[(?:a )?quality\] \[(\w+)\]", r"[\1]", en)
    mem_m, mem_f = (re.sub(r"\{1:(\w+)\} \{2:\w+\}", r"{1:\1}", r) for r in (mem_m, mem_f))
    slots = [h for h in re.findall(r"\[([a-z /]+)\]", en) if h not in ("he", "his")]
    for g, ru in (("m", mem_m), ("f", mem_f)):
        P, p, poss, R, felt = PRON[g]
        if not slots:
            for key in dict.fromkeys([en, MEM_PREFIX.sub("", en)]):
                dict_rows.append(f"@mem_{g}:{key.replace('[he]', p).replace('[his]', poss)}\t{ru.strip()}")
            continue
        k, kinds = [2], {}

        def slot(m):
            k[0] += 1
            kinds[k[0]] = (TABLE_SLOTS.get(m.group(1)) or "any" if m.group(1) in NAMES or m.group(1) in TABLE_SLOTS
                           else "tr" if m.group(1) in PHRASES else "np")
            return f"{{{k[0]}:{kinds[k[0]]}}}"

        # the game drops the preposition of the caption in a memory ("remembering  a fine Trade Depot", live1); a
        # caption that would start with its slot keeps it (a bare "{3:any}" would read every memory)
        bare = MEM_PREFIX.sub("", en)
        en_pat = re.sub(r"\[([a-z /]+)\]", lambda m: m.group(0) if m.group(1) in ("he", "his") else slot(m),
                        en if re.match(r"\[(?!he\]|his\])", bare) else bare)
        en_pat = en_pat.replace("[he]", p).replace("[his]", poss)
        ru_pat = re.sub(r"\{(\d)(:\w+)?\}", lambda m: f"{{{int(m.group(1)) + 2}"
                        f"{(m.group(2) or '') if kinds.get(int(m.group(1)) + 2) == 'np' else ''}}}", ru.strip())
        for verb_en, verb_ru in verbs(felt):
            for sp in (" ", "  "):
                pats.append(f"{P} {verb_en} {{2:@memverb}}{sp}{en_pat}.\t{R} {verb_ru} {{1}}, {{2}} {ru_pat}.")
        if not re.match(r"\{\d", en_pat):  # a note starting with its slot would read any note
            for k_en, k_ru in NOTE_KINDS:
                pats.append(f"{g}:{k_en} {en_pat} in {{2:num}}\t{k_ru} {ru_pat}, {{2}} г.")
for g in ("m", "f"):
    P, p, poss, R, felt = PRON[g]
    # W15 (live6_unit_memories): the memory tab frame "<Emotion noun> remembering  <event>." has no pronoun
    for sp in (" ", "  "):
        pats.insert(1, f"{{1:@emonoun}} {{2:@memverb}}{sp}{{3:@mem_{g}}}.\t{{1}}, {{2}} {{3}}.")
    for verb_en, verb_ru in verbs(felt):
        for sp in (" ", "  "):
            # before the slot patterns: an exact memory wins
            pats.insert(1, f"{P} {verb_en} {{2:@memverb}}{sp}{{3:@mem_{g}}}.\t{R} {verb_ru} {{1}}, {{2}} {{3}}.")
    for sp in (" ", "  "):  # "She didn't feel anything remembering  X." (exe "didn't feel " + "anything")
        pats.insert(1, f"{P} didn't feel anything {{2:@memverb}}{sp}{{3:@mem_{g}}}.\t{R} ничего не почувствовал{'а' if g == 'f' else ''}, {{2}} {{3}}.")

open(os.path.join(root, "data", "m1", "sd_thoughts.tsv"), "w", encoding="utf-8", newline="\n").write("\n".join(dict_rows) + "\n")
open(os.path.join(root, "data", "patterns_thoughts.tsv"), "w", encoding="utf-8", newline="\n").write("\n".join(pats) + "\n")
print(len(dict_rows) - 1, "table rows,", len(pats) - 1, "patterns")

# a passing change of character: "He  is currently more confident." -> «Сейчас в нём больше уверенности в себе.»
facet_rows = [f"@facet:{en}\t{ru}" for en, ru, *_ in rows("facets.tsv") if ru]
facet_pats = []
for g, where in (("m", "нём"), ("f", "ней")):
    P = PRON[g][0]
    for sp in (" ", "  "):
        facet_pats.append(f"{P}{sp}is currently {{1:@facet}}.\tСейчас в {where} {{1}}.")
# a lasting change, memories tab (exe 0x48be90: "Became " + change [+ " and learned to " + "value "|"disdain " + value],
# "Learned to " + "value "|"disdain " + value): no pronoun in the line, so the Russian is gender-free
VALUES = [("law", "закон"), ("loyalty", "верность"), ("family", "семью"), ("friendship", "дружбу"), ("power", "власть"),
          ("truth", "правду"), ("cunning", "хитрость"), ("eloquence", "красноречие"), ("fairness", "справедливость"),
          ("decorum", "приличия"), ("tradition", "традиции"), ("artwork", "искусство"), ("cooperation", "сотрудничество"),
          ("independence", "независимость"), ("stoicism", "стойкость"), ("introspection", "самоанализ"),
          ("self-control", "самообладание"), ("tranquility", "спокойствие"), ("harmony", "гармонию"),
          ("merriment", "веселье"), ("craftsmanship", "мастерство"), ("martial prowess", "воинское умение"),
          ("skill", "умение"), ("hard work", "усердный труд"), ("sacrifice", "самопожертвование"),
          ("competition", "соперничество"), ("perseverance", "упорство"), ("leisure time", "досуг"),
          ("commerce", "торговлю"), ("romance", "романтику"), ("nature", "природу"), ("peace", "мир"),
          ("knowledge", "знания")]
facet_rows += [f"@valacc:{en}\t{ru}" for en, ru in VALUES]
for en, ru in (("value", "ценит"), ("disdain", "презирает")):
    facet_pats.append(f"Became {{1:@facet}} and learned to {en} {{2:@valacc}}.\tТеперь в характере {{1}}; теперь {ru} {{2}}.")
    facet_pats.append(f"Learned to {en} {{1:@valacc}}.\tТеперь {ru} {{1}}.")
facet_pats.append("Became {1:@facet}.\tТеперь в характере {1}.")
with open(os.path.join(root, "data", "m1", "sd_thoughts.tsv"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(facet_rows) + "\n")
with open(os.path.join(root, "data", "patterns_thoughts.tsv"), "a", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(facet_pats) + "\n")
print(len(facet_rows), "facet rows")
