"""Lexicon lines that follow the Russian DF wiki (its editor's glossary sheet, work/wiki/sheet.csv; the wiki takes priority
over ours, user 2026-12-04). Where the wiki and our old wording disagreed, the user's poll and the players' dfint
dictionary (work/wiki/2026-12-04/dfint_dictionary.csv) decide. Each (key, term) below is declined with pymorphy3 into a
lexicon noun line, plus the key's "g" line when the lexicon has one. Writes data/wiki/w7_sheet.tsv (sorted after w5/w6,
so it wins there); tools/apply_wiki.py puts it over the lexicon.
Usage: python -I tools/gen_wiki_lex.py && python -I tools/apply_wiki.py"""
import glob, os, sys
import pymorphy3
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = pymorphy3.MorphAnalyzer()
CASES = ["nomn", "gent", "datv", "accs", "ablt", "loct"]

# key -> wiki term (work/wiki/sheet.csv, kinds Деревья, Культуры, Навыки, Существа, Камни); the sheet names a tree or
# a crop by the plant, so "X tree" / "X plant" take it whole
WIKI = {
    "abaca tree": "абака", "almond tree": "миндаль", "apricot tree": "абрикос", "avocado tree": "авокадо",
    "banana tree": "банан", "bitter orange tree": "померанец", "carambola tree": "карамбола", "cashew tree": "кешью",
    "cherry tree": "вишня", "citron tree": "цитрон", "coffee tree": "кофе", "desert lime tree": "пустынный лайм",
    "durian tree": "дуриан", "finger lime tree": "пальчиковый лайм", "ginkgo tree": "гинкго", "guava tree": "гуава",
    "hazel tree": "орешник", "kumquat tree": "кумкват", "lime tree": "лайм", "lychee tree": "личи",
    "olive tree": "олива", "orange tree": "апельсин", "papaya tree": "папайя", "paradise nut tree": "райский орех",
    "pear tree": "груша", "pecan tree": "пекан", "persimmon tree": "хурма", "plum tree": "слива",
    "pomegranate tree": "гранат", "pomelo tree": "помело", "rambutan tree": "рамбутан", "round lime tree": "круглый лайм",
    "sand pear tree": "песочная груша", "walnut tree": "грецкий орех",
    "puddingstone": "пудинговый конгломерат", "sole": "морской язык",
    # the wiki article: «Черт или кремнистый сланец», the text says кремнистый сланец (wiki admin, 2026-12-04)
    "chert": "кремнёвый сланец",
    "bambara groundnut plant": "бамбарский земляной орех", "broad bean plant": "бобы", "cotton plant": "хлопчатник",
    "cowpea plant": "коровий горох", "finger millet plant": "дагусса", "foxtail millet plant": "могар",
    "maize plant": "кукуруза", "mung bean plant": "бобы мунг", "onion plant": "репчатый лук", "pepper plant": "перец",
    "pineapple plant": "ананас", "potato plant": "картофель", "purple yam plant": "пурпурный батат", "radish plant": "редис",
    "ramie plant": "рами", "rice plant": "рис", "soybean plant": "соя",
    "strawberry plant": "клубника", "string bean plant": "фасоль", "sweet potato plant": "сладкий картофель", "teff plant": "метличка",
    "tomato plant": "томат", "turnip plant": "турнепс", "urad bean plant": "урда", "white millet plant": "пшено",
    "white yam plant": "белый батат", "wild carrot plant": "дикая морковь", "red bean plant": "красная фасоль",
    "animal caretaker": "ветеринар", "animal dissector": "потрошитель животных", "fish dissector": "потрошитель рыбы",
    "fisherdwarf": "рыболов", "fishery worker": "рыбник", "ranger": "егерь", "metalsmith": "обработчик металла",
    "stoneworker": "обработчик камня", "tanner": "дубильщик",
    "giant saltwater crocodile": "гигантский морской крокодил", "leopard seal man": "человек-морской леопард",
    # the seed of a crop the wiki renamed follows the crop (raws [SEED:...]; grains are «зерно X»)
    "bambara groundnut": "бамбарский земляной орех", "broad bean": "боб", "cowpea": "коровий горох",
    "finger millet": "зерно дагуссы", "foxtail millet": "зерно могара", "teff": "зерно метлички",
    "white millet": "пшено", "maize": "зерно кукурузы", "mung bean": "боб мунг", "urad bean": "боб урд",
    "red bean": "красная фасоль", "string bean": "фасоль",
    # user poll 2026-12-04 and the players' dfint dictionary (work/wiki/2026-12-04/dfint_dictionary.csv) for the terms
    # where the wiki and our old wording disagreed
    "merman": "тритон", "rope reed": "верёвочный тростник", "salmon": "нерка", "manera": "менера",
}
# words that never decline (borrowed nouns on -о/-и/-у/-е) and fixed tails after the head noun
INDECL = {"авокадо", "кешью", "кофе", "гинкго", "личи", "помело", "рами", "мунг", "урд"}



# animate keys (people and creatures); every other key is a thing
ANIMATE = {"merman", "salmon", "manera", "animal caretaker", "animal dissector", "fish dissector", "fisherdwarf", "fishery worker", "ranger",
           "metalsmith", "stoneworker", "tanner", "giant saltwater crocodile", "leopard seal man", "sole"}
# terms pymorphy reads as another word or does not know: gender code and 12 forms
MANUAL = {
    "дагусса": ("fi", "дагусса|дагуссы|дагуссе|дагуссу|дагуссой|дагуссе|дагуссы|дагусс|дагуссам|дагуссы|дагуссами|дагуссах"),
    "метличка": ("fi", "метличка|метлички|метличке|метличку|метличкой|метличке|метлички|метличек|метличкам|метлички|метличками|метличках"),
    "менера": ("fa", "менера|менеры|менере|менеру|менерой|менере|менеры|менер|менерам|менер|менерами|менерах"),
    "карамбола": ("fi", "карамбола|карамболы|карамболе|карамболу|карамболой|карамболе|карамболы|карамбол|карамболам|карамболы|карамболами|карамболах"),
}
# words pymorphy reads as another lemma: (lemma, gender)
FORCE = {"черт": "masc", "дуриан": "masc", "кумкват": "masc", "солей": "masc"}


def head_parse(w):
    """the noun parse of w as a lemma in the nominative (its own word, not a form of another one)"""
    ps = [p for p in M.parse(w) if "NOUN" in p.tag and "nomn" in p.tag]
    own = [p for p in ps if p.normal_form == w or "Pltm" in p.tag]
    if w in FORCE:
        own = [p for p in own if p.tag.gender == FORCE[w]] or [p for p in M.parse(w) if p.tag.gender == FORCE[w] and "NOUN" in p.tag]
    return (own or ps or M.parse(w))[0]


def decline(term, anim):
    """12 forms (sg nom..prep, pl nom..prep) and the gender code (m/f/n/p + i/a) of a Russian noun phrase"""
    words = term.split(" ")
    # the head: the first word that is no adjective; adjectives before it agree, words after it stay as they are
    head = next(i for i, w in enumerate(words) if w in INDECL or not any(p.tag.POS == "ADJF" and "nomn" in p.tag for p in M.parse(w)))
    hp = None if words[head] in INDECL else head_parse(words[head])
    plural_only = hp is not None and ("Pltm" in hp.tag or hp.tag.number == "plur")
    gender = "p" if plural_only else ("m" if hp is None else {"masc": "m", "femn": "f", "neut": "n"}.get(hp.tag.gender, "m"))
    if hp is None and words[head] in ("рами",):
        gender = "n"

    def phrase(case, num):
        parts = []
        for i, w in enumerate(words):
            if i > head or w in INDECL:
                parts.append(w); continue
            if i == head:
                f = hp.inflect({case, num})
            else:
                p = next(x for x in M.parse(w) if x.tag.POS == "ADJF")
                tags = {case, num}
                if num == "sing":
                    tags.add({"m": "masc", "f": "femn", "n": "neut", "p": "masc"}[gender])
                if case == "accs" and (num == "plur" or gender == "m"):
                    tags.add("anim" if anim else "inan")
                f = p.inflect(tags)
            if not f:
                return None
            parts.append(f.word)
        return " ".join(parts)

    if term in MANUAL:
        g, forms = MANUAL[term]
        return forms.split("|"), g
    sing = [phrase(c, "plur" if plural_only else "sing") for c in CASES]
    plur = [phrase(c, "plur") for c in CASES]
    if None in sing:
        print(f"cannot decline {term!r}"); sys.exit(1)
    if None in plur:  # a mass noun (рис, просо): the singular stands for the plural
        plur = sing
    # accusative by animacy (pymorphy guesses it for unknown words): a thing's equals its nominative, a being's its
    # genitive (masculine singular and every plural)
    # a masculine noun in -а/-я (пьяница, старейшина) keeps its accusative in -у/-ю
    if (gender in "mp" or plural_only) and not (gender == "m" and words[head][-1:] in "ая"):
        sing[3] = sing[1] if anim else sing[0]
    if gender == "n" and not anim:
        sing[3] = sing[0]
    plur[3] = plur[1] if anim else plur[0]
    return sing + plur, gender + ("a" if anim else "i")


if __name__ == "__main__":  # tools/gen_prof_lex.py imports decline()
    lex = {}
    for p in [os.path.join(ROOT, "data", "lexicon.tsv")] + sorted(glob.glob(os.path.join(ROOT, "data", "lex", "*.tsv"))):
        for l in open(p, encoding="utf-8"):
            f = l.rstrip("\n").split("\t")
            if f[0] in ("n", "a", "g") and len(f) >= 3:
                lex.setdefault(f[1], {})[f[0]] = f
    rows = ["# wiki terms (tools/gen_wiki_lex.py from work/wiki/sheet.csv; the wiki has priority, user 2026-12-04)"]
    for key, term in WIKI.items():
        if key not in lex or "n" not in lex[key]:
            print("not in the lexicon:", key); continue
        forms, g = decline(term, key in ANIMATE)
        n = lex[key]["n"]
        rows.append("\t".join(["n", key, n[2], g, "|".join(forms)]))
        if "g" in lex[key]:
            old = lex[key]["g"][2]
            rows.append("\t".join(["g", key, ("из " if old.startswith("из ") else "") + forms[1]]))
        elif "a" in lex[key]:
            rows.append("\t".join(["g", key, "из " + forms[1]]))  # the wiki term has no adjective of its own
    open(os.path.join(ROOT, "data", "wiki", "w7_sheet.tsv"), "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
    print(len(rows) - 1, "lines")
