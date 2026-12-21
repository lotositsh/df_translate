# generates data/patterns_artforms.tsv (run from the project root): descriptions of generated poetic,
# musical and dance forms (legends / fortress mode).
# Design: the engine has no tables outside dict.tsv, so closed word sets become
#  * V(): slotless "vocabulary" patterns (English phrase -> Russian phrase) used through {N:tr} / {N:list} slots,
#    always in the nominative so that one Russian form fits every frame;
#  * P(): sentence patterns; a set of one-word values that needs agreement is expanded here.
# Names of forms and places are {N:made}; words the game makes up (instruments, scales, rhythms, beats,
# chords, dance moves) are {N:made}: transliterated to Cyrillic and declined (user rule: no Latin on screen).
import itertools, re
V = {}      # vocabulary: en -> ru
PAT = []    # sentence patterns (en, ru)

def v(en, ru):
    assert V.get(en, ru) == ru, (en, V.get(en), ru)
    V[en] = ru

def p(en, ru):
    # a sentence that starts with a made-up word starts with a capital ("Нукад всегда ведёт...")
    m = re.match(r"\{(\d+)\}", ru)
    if m and re.match(r"((The|Each|Each of the) )?\{%s:made\}" % m[1], en):
        ru = "{%s:cap}" % m[1] + ru[m.end():]
    PAT.append((en, ru))

def cap(s):
    return s[:1].upper() + s[1:]

# ---------- numerals ----------
def numword(n):
    ones = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    tens = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
    if n < 20: return ones[n]
    return tens[n // 10] + ("" if n % 10 == 0 else "-" + ones[n % 10])
def ordsuf(n):
    return f"{n}th" if 10 <= n % 100 <= 20 else f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


NW = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
CM = "один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать двадцать".split()
CG = "одного двух трёх четырёх пяти шести семи восьми девяти десяти одиннадцати двенадцати тринадцати четырнадцати пятнадцати шестнадцати семнадцати восемнадцати девятнадцати двадцати".split()
ORD = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth".split()
ORD_NOM = "первая вторая третья четвёртая пятая шестая седьмая восьмая девятая десятая одиннадцатая двенадцатая тринадцатая четырнадцатая пятнадцатая шестнадцатая".split()
ORD_GEN = [o[:-2] + "ой" if not o.endswith("ья") else o[:-2] + "ьей" for o in ORD_NOM]

TENS = {20: "двадцать", 30: "тридцать", 40: "сорок", 50: "пятьдесят", 60: "шестьдесят", 70: "семьдесят", 80: "восемьдесят", 90: "девяносто"}
def count(n, forms, g):
    """nominative phrase 'n noun' for 1..99; forms = (nom_sg, gen_sg, gen_pl); g = m|f|n"""
    last = n % 10 if n % 100 not in range(11, 15) else 5
    def unit(u):
        if u == 1: return {"m": "один", "f": "одна", "n": "одно"}[g]
        if u == 2: return {"m": "два", "f": "две", "n": "два"}[g]
        return CM[u - 1]
    if n <= 10 or n in range(11, 20):
        num = unit(n) if n < 3 else CM[n - 1]
    elif n % 10 == 0:
        num = TENS[n] if n < 100 else None
    else:
        num = TENS[n - n % 10] + " " + unit(n % 10)
    noun = forms[0] if last == 1 else forms[1] if last in (2, 3, 4) else forms[2]
    return num + " " + noun

def adj_forms(m):
    """masculine adjective (one or two words) -> (m, f, n, pl)"""
    out = [[], [], [], []]
    for w in m.split():
        if w == "частично":
            for i in range(4): out[i].append(w)
            continue
        if w.endswith("ый"): s = ("ый", "ая", "ое", "ые")
        elif w.endswith("ий"): s = ("ий", "ая", "ое", "ие")
        elif w.endswith("ой"): s = ("ой", "ая", "ое", "ие")
        else: raise ValueError(w)
        for i in range(4): out[i].append(w[:-2] + s[i])
    return tuple(" ".join(x) for x in out)

def adj_genpl(m):
    return " ".join(w if w == "частично" else w[:-2] + ("ых" if w.endswith("ый") else "их") for w in m.split())

# ======================================================================
# POETRY
# ======================================================================
p("The rules of the form are applied by poets to produce individual poems which can be recited.",
  "Правила формы применяют поэты, чтобы создавать отдельные стихотворения, которые можно декламировать.")
p("The form guides poets during improvised performances.", "Форма направляет поэтов во время импровизированных выступлений.")

# --- stanza kinds
# (en sg, en pl, gender, nom sg, gen sg, gen pl)
K = [
    ("couplet", "couplets", "n", "двустишие", "двустишия", "двустиший"),
    ("tercet", "tercets", "m", "терцет", "терцета", "терцетов"),
    ("quatrain", "quatrains", "m", "катрен", "катрена", "катренов"),
    ("quintain", "quintains", "n", "пятистишие", "пятистишия", "пятистиший"),
    ("sexain", "sexains", "n", "шестистишие", "шестистишия", "шестистиший"),
    ("septet", "septets", "m", "септет", "септета", "септетов"),
    ("octet", "octets", "m", "октет", "октета", "октетов"),
    ("line", "lines", "f", "строка", "строки", "строк"),
    ("verse paragraph", "verse paragraphs", "m", "стиховой абзац", "стихового абзаца", "стиховых абзацев"),
]
LINEN = {9: "девятистрочн", 10: "десятистрочн", 11: "одиннадцатистрочн", 12: "двенадцатистрочн", 13: "тринадцатистрочн",
         14: "четырнадцатистрочн", 15: "пятнадцатистрочн", 16: "шестнадцатистрочн"}
for n, st in LINEN.items():
    K.append((f"{NW[n-1]}-line stanza", f"{NW[n-1]}-line stanzas", "f", st + "ая строфа", st + "ой строфы", st + "ых строф"))
KS = K[:]    # kinds with quantifiers
STANZA = ("stanza", "stanzas", "f", "строфа", "строфы", "строф")

def art(en):
    return "an " + en if en[0] in "aeiou" else "a " + en

RANGES = [(a, b) for a in range(1, 9) for b in range(a + 1, 10) if b - a <= 2]
for (e1, e2, g, nom, gs, gp) in KS:
    forms = (nom, gs, gp)
    sing = {"m": ("единственный", "ещё один"), "f": ("единственная", "ещё одна"), "n": ("единственное", "ещё одно")}[g]
    v(art(e1), nom)
    v("another " + e1, sing[1] + " " + nom)
    v("a single " + e1, sing[0] + " " + nom)
    for n in range(2, 10):
        v(f"{NW[n-1]} {e2}", count(n, forms, g))
        v(f"another {NW[n-1]} {e2}", "ещё " + count(n, forms, g))
    for a, b in RANGES:
        r = f"от {CG[a-1]} до {CG[b-1]} {gp}"
        if g == "f" and a == 1:
            r = f"от {CG[a-1][:-2]}ой до {CG[b-1]} {gp}"
        v(f"{NW[a-1]} to {NW[b-1]} {e2}", r)
        v(f"another {NW[a-1]} to {NW[b-1]} {e2}", "ещё " + r)
    v(f"a series of {e2}", f"серия {gp}")
    v(f"numerous series of {e2}", f"множество серий {gp}")
    v(f"an extremely long series of {e2}", f"чрезвычайно длинная серия {gp}")

p("The poem is divided into {1:list}.", "Стихотворение делится так: {1}.")
for n in range(2, 7):
    p(f"The poem is divided into {NW[n-1]} distinct parts: {{1:list}}.", count(n, ("часть", "части", "частей"), "f").capitalize() + " стихотворения: {1}.")
p("The poem is {1:tr}.", "Стихотворение: {1}.")

# --- rhetorical devices
DEV = {"assonance": "ассонанс", "antanaclasis": "антанаклаза", "elision": "элизия", "consonance": "консонанс",
       "internal rhyme": "внутренняя рифма", "onomatopoeia": "звукоподражание", "alliteration": "аллитерация",
       "metaphor": "метафора", "symbolism": "символизм", "metonymy": "метонимия", "simile": "сравнение",
       "synchysis": "синхиза", "epenthesis": "эпентеза", "ambiguity": "неоднозначность", "allegory": "аллегория",
       "juxtaposition": "противопоставление", "vivid imagery": "яркая образность"}
for k, r in DEV.items():
    v(k, r)
p("Use of {1:list} is characteristic of the form.", "Характерные приёмы формы: {1}.")

# --- parallelism
PAR = [("share an underlying meaning", "имеют общий основной смысл", True),
       ("contrast underlying meaning", "противопоставляют основной смысл", True),
       ("have similar grammatical structures", "имеют сходное грамматическое строение", True),
       ("reverse grammatical structures", "обращают грамматическое строение", True),
       ("have reversed word orders", "имеют обратный порядок слов", True),
       ("use the same placement of allusions", "размещают аллюзии одинаково", True),
       ("are required to maintain phrasing", "обязаны сохранять фразировку", True)]
for en, ru, adv in PAR:
    for a_en, a_ru in (("", ""), ("often ", "часто "), ("sometimes ", "иногда ")):
        for they in ("", "they "):
            sp = en.split(" ", 1)
            if sp[0] in ("are",):          # "are often required to ..."
                e = f"{they}are {a_en}{sp[1]}"
                r = ru.replace("обязаны", a_ru + "обязаны") if a_ru else ru
            else:
                e = f"{they}{a_en}{en}"
                r = a_ru + ru
            v(e, r)
for they in ("", "they "):
    v(they + "present different views of the same subject", "представляют разные взгляды на одну и ту же тему")
p("Certain lines {1:list}.", "Некоторые строки {1}.")
p("A form of parallelism is common throughout the poem, in that certain lines {1:list}.", "Параллелизм распространён по всему стихотворению: некоторые строки {1}.")
p("Forms of parallelism are common throughout the poem, in that certain lines {1:list}.", "Параллелизм распространён по всему стихотворению: некоторые строки {1}.")

# --- visual presentation
VIS = {"lines which emerge when reading along certain prescribed paths across the body of the poem": "строки, возникающие при чтении по определённым путям через всё стихотворение",
       "lines which emerge when reading along certain prescribed paths": "строки, возникающие при чтении по определённым путям",
       "lines which can be read orthogonally across the standard lines": "строки, которые можно читать поперёк обычных строк",
       "lines which can be read backwards as well as forwards": "строки, которые можно читать и вперёд, и назад",
       "lines with different readings depending on word breaks": "строки, читающиеся по-разному в зависимости от разбиения на слова"}
for k, r in VIS.items():
    v(k, r)
p("Linguistic skill is required in the visual presentation as well, as {1:any} must feature {2:tr}.",
  "Визуальная подача тоже требует мастерства: в {1} должны быть {2}.")

# --- meters
FOOT = {"iambic": "ямб", "spondaic": "спондей", "trochaic": "хорей", "tribrachic": "трибрахий", "pyrrhic": "пиррихий",
        "antibacchic": "антибакхий", "bacchic": "бакхий", "amphibrachic": "амфибрахий", "dactylic": "дактиль",
        "cretic": "кретик", "anapaestic": "анапест", "molossic": "молосс"}
METER = ["monometer", "dimeter", "trimeter", "tetrameter", "pentameter", "hexameter", "heptameter", "octameter"]
METER_RU = ["одностопный", "двустопный", "трёхстопный", "четырёхстопный", "пятистопный", "шестистопный", "семистопный", "восьмистопный"]
for (f, fr) in FOOT.items():
    for m, mr in zip(METER, METER_RU):
        v(f"{f} {m}", f"{mr} {fr}")
ST = {"stressed": "ударный", "unstressed": "безударный"}
TONE = {"even": "ровный", "uneven": "неровный"}
WEIGHT = {"long": "долгий", "short": "краткий"}
for tbl in (ST, TONE, WEIGHT):
    ks = list(tbl)
    for n in (2, 3):
        for combo in itertools.product(ks, repeat=n):
            v("-".join(combo), "-".join(tbl[c] for c in combo))
# feet and syllables as counted phrases
for n in range(1, 21):
    v(f"{NW[n-1]} syllable" + ("" if n == 1 else "s"), count(n, ("слог", "слога", "слогов"), "m"))
    v(f"{NW[n-1]} " + ("foot" if n == 1 else "feet"), count(n, ("стопа", "стопы", "стоп"), "f"))
SUBJ_HAS = [("Each line", "В каждой строке"), ("The poem", "В стихотворении"), ("It", "Здесь")]
for o, on, og in zip(ORD, ORD_NOM, ORD_GEN):
    SUBJ_HAS.append((f"The {o} line", ("Во " if og.startswith("втор") else "В ") + og + " строке"))
for s_en, s_ru in SUBJ_HAS:
    p(f"{s_en} has {{1:tr}}.", s_ru + ": {1}.")
    p(f"{s_en} has {{1:tr}} with a tone pattern of {{2:tr}}.", s_ru + ": {1}, тональная схема: {2}.")
    p(f"{s_en} has {{1:tr}} with an accent pattern of {{2:tr}} (qualitative {{3:tr}}).", s_ru + ": {1}, схема ударений: {2} (качественный размер: {3}).")
    p(f"{s_en} has {{1:tr}} with an accent pattern of {{2:tr}}.", s_ru + ": {1}, схема ударений: {2}.")
    p(f"{s_en} has {{1:tr}} with a syllable weight pattern of {{2:tr}} (quantitative {{3:tr}}).", s_ru + ": {1}, схема долготы слогов: {2} (количественный размер: {3}).")
    p(f"{s_en} has {{1:tr}} with a syllable weight pattern of {{2:tr}}.", s_ru + ": {1}, схема долготы слогов: {2}.")
p("It has lines with {1:tr}.", "Здесь строки: {1}.")
for cz_en, cz_ru in (("initial", "начальная"), ("medial", "срединная"), ("terminal", "конечная")):
    a = "an" if cz_en[0] in "aeiou" else "a"
    p(f"Every line of the poem has {a} {cz_en} caesura.", f"В каждой строке стихотворения {cz_ru} цезура.")
    p(f"It has {a} {cz_en} caesura.", f"Здесь {cz_ru} цезура.")

# --- rhyme
p("The ending of each line of the poem shares the same rhyme.", "Окончания всех строк стихотворения рифмуются одинаково.")
p("The ending of each line of the poem shares the same rhyme, though the rhyming doesn't have to be perfect.",
  "Окончания всех строк стихотворения рифмуются одинаково, хотя рифма не обязана быть точной.")
p("The rhyme scheme of the poem is {1:any}.", "Схема рифмовки стихотворения: {1}.")
p("The rhyme scheme respecting the full poem is {1:any}.", "Схема рифмовки всего стихотворения: {1}.")

# --- perspective
PERSP = {"a party to a debate": "участника спора", "a relative of the author": "родственника автора", "an animal": "животного",
         "a fictional poet": "вымышленного поэта", "the author": "автора", "a traveler": "путешественника",
         "a soldier": "солдата", "a historical figure": "исторической личности"}
for k, r in PERSP.items():
    p(f"{{1:any}} is always written from the perspective of {k}.", "{1} всегда написано от лица " + r + ".")

# --- refrain
LN = {NW[i]: str(i + 1) for i in range(20)}
for w, d in LN.items():
    p(f"The refrain occurs as line {w}.", f"Припев - строка {d}.")
    for w2, d2 in LN.items():
        if int(d2) > int(d):
            p(f"The refrain occurs as lines {w} and {w2}.", f"Припев - строки {d} и {d2}.")

# --- subjects of line/part statements (nominative vocabulary)
SUBJ_KINDS = [(k[0], k[4], k[2]) for k in K[:7]] + [("stanza", STANZA[4], "f"), ("verse paragraph", "стихового абзаца", "m")]
EACH = {"m": "каждого", "n": "каждого", "f": "каждой"}
for o, on in zip(ORD, ORD_NOM):
    v(f"The {o} line", cap(on) + " строка")
    v(f"The {o} part", cap(on) + " часть")
    for ke, kg, g in SUBJ_KINDS:
        v(f"The {o} line of the {ke}", f"{cap(on)} строка {kg}")
        v(f"The {o} line of each {ke}", f"{cap(on)} строка {EACH[g]} {kg}")
    v(f"The {o} line of the poem", cap(on) + " строка стихотворения")
# `each X` needs the nominative-adjusted genitive: kg is already the genitive singular of the kind
# line statements: verb, Russian (subject is feminine singular), object case (gen|nom)
LV = [("shares the underlying meaning of", "разделяет основной смысл {O} строки", "gen"),
      ("contrasts the underlying meaning of", "противопоставляет основной смысл {O} строки", "gen"),
      ("must expand the idea of", "должна развивать идею {O} строки", "gen"),
      ("presents a different view of the subject of", "представляет иной взгляд на тему {O} строки", "gen"),
      ("has the same grammatical structure as", "имеет то же грамматическое строение, что и {O} строка", "nom"),
      ("uses the same placement of allusions as", "размещает аллюзии так же, как {O} строка", "nom"),
      ("reverses the word order of", "обращает порядок слов {O} строки", "gen"),
      ("reverses the grammatical structure of", "обращает грамматическое строение {O} строки", "gen"),
      ("is required to maintain the phrasing of", "обязана сохранять фразировку {O} строки", "gen"),
      ("is required to maintain the phrasing of", "обязана сохранять фразировку {O} строки", "gen")]
for ven, vru, case in LV:
    for o, on, og in zip(ORD, ORD_NOM, ORD_GEN):
        p(f"{{1:tr}} {ven} the {o} line.", "{1} " + vru.replace("{O}", og if case == "gen" else on) + ".")
# line statements without an object: "X must make use of Y"
p("{1:tr} must make use of {2:list}.", "{1}: обязательные приёмы - {2}.")
p("It must make use of {1:list}.", "Обязательные приёмы - {1}.")

# --- purposes: "intended to ..." / "is intended to ..." / topics
# topic forms: nom, acc, gen, prep
TOP = {
    "the past": ("прошлое", "прошлое", "прошлого", "прошлом"),
    "the future": ("будущее", "будущее", "будущего", "будущем"),
    "current events": ("текущие события", "текущие события", "текущих событий", "текущих событиях"),
    "the concept of family": ("понятие семьи", "понятие семьи", "понятия семьи", "понятии семьи"),
    "the concept of death": ("понятие смерти", "понятие смерти", "понятия смерти", "понятии смерти"),
    "the concept of nature": ("понятие природы", "понятие природы", "понятия природы", "понятии природы"),
    "the concept of hunting": ("понятие охоты", "понятие охоты", "понятия охоты", "понятии охоты"),
    "the concept of war": ("понятие войны", "понятие войны", "понятия войны", "понятии войны"),
    "family": ("семья", "семью", "семьи", "семье"),
    "death": ("смерть", "смерть", "смерти", "смерти"),
    "nature": ("природа", "природу", "природы", "природе"),
    "someone recently retired": ("недавно ушедший на покой", "недавно ушедшего на покой", "недавно ушедшего на покой", "недавно ушедшем на покой"),
    "someone recently deceased": ("недавно умерший", "недавно умершего", "недавно умершего", "недавно умершем"),
    "alcoholic beverages": ("алкогольные напитки", "алкогольные напитки", "алкогольных напитков", "алкогольных напитках"),
    "a specific wilderness region": ("определённая дикая местность", "определённую дикую местность", "определённой дикой местности", "определённой дикой местности"),
    "mining": ("добыча руды", "добычу руды", "добычи руды", "добыче руды"),
    "the hunt": ("охота", "охоту", "охоты", "охоте"),
    "an abstract concept": ("отвлечённое понятие", "отвлечённое понятие", "отвлечённого понятия", "отвлечённом понятии"),
    "a specific place": ("определённое место", "определённое место", "определённого места", "определённом месте"),
    "a historical figure": ("историческая личность", "историческую личность", "исторической личности", "исторической личности"),
    "a lover": ("возлюбленный", "возлюбленного", "возлюбленного", "возлюбленном"),
    "a journey": ("путешествие", "путешествие", "путешествия", "путешествии"),
    "immortality": ("бессмертие", "бессмертие", "бессмертия", "бессмертии"),
    "mercy": ("милосердие", "милосердие", "милосердия", "милосердии"),
    "someone's character": ("чей-то характер", "чей-то характер", "чьего-то характера", "чьём-то характере"),
    "a chosen subject": ("избранная тема", "избранную тему", "избранной темы", "избранной теме"),
    "the subject of the poem": ("тема стихотворения", "тему стихотворения", "темы стихотворения", "теме стихотворения"),
}
for k, f in TOP.items():
    v(k, f[0])
# verbs with an object: (en, ru template with the case of the object)
OV = [("describe", "описать {acc}", "acc"), ("complain about", "пожаловаться на {acc}", "acc"), ("praise", "восхвалить {acc}", "acc"),
      ("satirize", "высмеять {acc}", "acc"), ("renounce", "отречься от {gen}", "gen"), ("beseech", "молить {acc}", "acc"),
      ("express grief over", "выразить скорбь о {prep}", "prep"), ("express pleasure with", "выразить радость от {gen}", "gen")]
IDX = {"nom": 0, "acc": 1, "gen": 2, "prep": 3}
for ven, vru, case in OV:
    for k, f in TOP.items():
        v(f"{ven} {k}", vru.replace("{" + case + "}", f[IDX[case]]))
for ven, vru, case in OV:
    # names are not declined: the English name stays as it is
    v_ru = vru.replace("{" + case + "}", "The {1}")
    p(f"{ven} The {{1:any}}", v_ru)
BARE = {"beseech": "молить", "teach a moral lesson": "преподать нравственный урок", "amuse the audience": "развлечь публику",
        "make an apology": "принести извинения", "console the audience": "утешить публику", "refuse consolation": "отказаться от утешения",
        "make an assertion": "высказать утверждение", "make a concession": "сделать уступку",
        "make a counter-assertion": "высказать встречное утверждение", "reflect on previous ideas": "поразмыслить над прежними идеями",
        "move away from previous ideas": "отойти от прежних идей", "offer a different perspective": "предложить иной взгляд",
        "develop the previous idea": "развить предыдущую идею", "synthesize previous ideas": "свести воедино прежние идеи",
        "undercut the previous assertion": "подорвать предыдущее утверждение", "invert the previous assertion": "обратить предыдущее утверждение"}
for k, r in BARE.items():
    v(k, r)
p("{1:tr} concerning {2:tr}", "{1}; тема: {2}")
p("{1:tr} concerning The {2:any}", "{1}; тема: The {2}")
p("{1:tr} intended to {2:tr}", "{1}; цель: {2}")
# poetic form heads
ADJ_P = {"": ("", "", ""), "solemn": ("торжественная", "торжественное", "торжественная"), "light": ("лёгкая", "лёгкое", "лёгкая"),
         "dramatic": ("драматическая", "драматическое", "драматическая"), "ribald": ("фривольная", "фривольное", "фривольная"),
         "reflective": ("рефлексивная", "рефлексивное", "рефлексивная")}
KIND_P = {"form": ("поэтическая форма", 0), "narrative": ("поэтическое повествование", 1), "riddle": ("поэтическая загадка", 2)}
for a, forms in ADJ_P.items():
    for k, (kr, gi) in KIND_P.items():
        en = f"a {a + ' ' if a else ''}poetic {k}"
        if a:
            v(en, f"{forms[gi]} {kr}")
        else:
            v(en, kr)
p("{1:any} is {2:tr}, originating in {3:any}.", "{1} - {2}; происхождение: {3}.")

# --- part / line statements
p("{1:tr} is intended to {2:tr}.", "{1}: цель - {2}.")
p("{1:tr} concerns {2:tr}.", "{1}: тема - {2}.")
MOOD = {"a riddle": "жанр - загадка", "a narrative": "жанр - повествование", "solemn": "характер - торжественный", "reflective": "характер - рефлексивный",
        "dramatic": "характер - драматический", "light": "характер - лёгкий", "ribald": "характер - фривольный"}
for k, r in MOOD.items():
    p(f"{{1:tr}} is {k}.", "{1}: " + r + ".")
    p(f"{{1:tr}} is {k} and concerns {{2:tr}}.", "{1}: " + r + "; тема - {2}.")

# ======================================================================
# DANCE
# ======================================================================
DADJ = {
    "large": "крупный", "weightless": "невесомый", "fluid": "плавный", "undulating": "волнообразный", "soft": "мягкий",
    "jerking": "рваный", "sharp-edged": "угловатый", "straight-lined": "прямолинейный", "high": "высокий", "low": "низкий",
    "loudly percussive": "громкий ударный", "softly percussive": "тихий ударный", "aborted": "прерванный",
    "partially realized": "частично выполненный", "energetic": "энергичный", "passionate": "страстный", "vivacious": "живой",
    "joyous": "радостный", "proud": "гордый", "flamboyant": "эффектный", "lively": "оживлённый", "spirited": "задорный",
    "vigorous": "бодрый", "intense": "интенсивный", "aggressive": "агрессивный", "powerful": "мощный", "sluggish": "вялый",
    "relaxed": "расслабленный", "passive": "пассивный", "subtle": "тонкий", "sensual": "чувственный", "debauched": "распутный",
    "twisting": "закрученный", "sprightly": "резвый", "sinuous": "извилистый", "graceful": "грациозный", "serene": "безмятежный",
    "calm": "спокойный", "grotesque": "гротескный", "crude": "грубый", "refined": "изысканный", "understated": "сдержанный",
    "delicate": "нежный", "elaborate": "изощрённый", "expressive": "выразительный", "strong": "сильный", "repeated": "повторный",
}
assert len(set(DADJ.values())) == len(DADJ)
DA = list(DADJ)
# the dance / section as a whole: masculine adjectives only ("характер: ...")
p("The form guides dancers during improvised performances.", "Форма направляет танцоров во время импровизированных выступлений.")
p("The rules of the form are applied by choreographers to produce individual dances which can be performed.",
  "Правила формы применяют хореографы, чтобы создавать отдельные танцы, которые можно исполнять.")
# pairs "A B" and "A and B" (vocabulary)
for a, b in itertools.permutations(DA, 2):
    if a == "repeated" or b == "repeated":
        continue
    v(f"{a} {b}", f"{DADJ[a]}, {DADJ[b]}")
    v(f"{a} and {b}", f"{DADJ[a]} и {DADJ[b]}")
for a in DA:
    if a == "repeated":
        continue
    p(f"The dance is {a}.", f"Характер танца: {DADJ[a]}.")
    p(f"This section is {a}.", f"Характер части: {DADJ[a]}.")
p("The dance is {1:tr}.", "Характер танца: {1}.")
p("This section is {1:tr}.", "Характер части: {1}.")
# three adjectives "A, B and C" via list slot is not possible (single adjectives are not in the vocabulary): skipped

# --- moves
# (en sg, ru sg, gender, en pl, ru pl, kind) kind: c = countable, s = semi (article in singular, mass plural), m = mass
MV = [
    ("raised arm", "поднятая рука", "f", "raised arms", "поднятые руки", "c"),
    ("raised left arm", "поднятая левая рука", "f", "raised left arms", "поднятые левые руки", "c"),
    ("raised right arm", "поднятая правая рука", "f", "raised right arms", "поднятые правые руки", "c"),
    ("spin", "вращение", "n", "spins", "вращения", "c"),
    ("forward bend", "наклон вперёд", "m", "forward bends", "наклоны вперёд", "c"),
    ("backward bend", "наклон назад", "m", "backward bends", "наклоны назад", "c"),
    ("leftward bend", "наклон влево", "m", "leftward bends", "наклоны влево", "c"),
    ("rightward bend", "наклон вправо", "m", "rightward bends", "наклоны вправо", "c"),
    ("leap", "прыжок", "m", "leaps", "прыжки", "c"),
    ("kick", "удар ногой", "m", "kicks", "удары ногой", "c"),
    ("left kick", "удар левой ногой", "m", "left kicks", "удары левой ногой", "c"),
    ("right kick", "удар правой ногой", "m", "right kicks", "удары правой ногой", "c"),
    ("leg lift", "подъём ноги", "m", "leg lifts", "подъёмы ног", "c"),
    ("left leg lift", "подъём левой ноги", "m", "left leg lifts", "подъёмы левой ноги", "c"),
    ("right leg lift", "подъём правой ноги", "m", "right leg lifts", "подъёмы правой ноги", "c"),
    ("body level change", "смена уровня тела", "f", "body level changes", "смены уровня тела", "c"),
    ("facial expression", "выражение лица", "n", "facial expressions", "выражения лица", "c"),
    ("hand gesture", "жест рукой", "m", "hand gestures", "жесты рукой", "c"),
    ("straight walk", "прямой шаг", "m", "straight walks", "прямые шаги", "c"),
    ("curved walk", "изогнутый шаг", "m", "curved walks", "изогнутые шаги", "c"),
    ("run", "пробежка", "f", "runs", "пробежки", "c"),
    ("sway", "покачивание", "n", "sway", "покачивание", "s"),
    ("arm carriage", "положение рук", "n", "arm carriage", "положение рук", "s"),
    ("body level", "уровень тела", "m", "body level", "уровень тела", "s"),
    ("footwork", "работа ног", "f", "footwork", "работа ног", "m"),
    ("independent body movement", "независимое движение тела", "n", "independent body movement", "независимое движение тела", "m"),
    ("movement along the line of dance", "движение по линии танца", "n", "movement along the line of dance", "движение по линии танца", "m"),
]
TURN_DIR = {"clockwise": "по часовой стрелке", "counterclockwise": "против часовой стрелки"}
TURN_FR = {"eighth": "на 1/8 оборота", "quarter": "на четверть оборота", "half": "на полуоборот",
           "eighth quarter": "на 1/8 четверти оборота", "eighth half": "на 1/8 полуоборота"}
for d, dr in TURN_DIR.items():
    for f, fr in TURN_FR.items():
        MV.append((f"{d} {f} turn", f"поворот {dr} {fr}", "m", f"{d} {f} turns", f"повороты {dr} {fr}", "c"))
# adjectives inside the noun phrase: adjective goes in front of the whole phrase, agreeing with the head
def with_adj(adj, phrase, g, plural):
    if adj is None:
        return phrase
    f = adj_forms(DADJ[adj])
    i = 3 if plural else {"m": 0, "f": 1, "n": 2}[g]
    return f[i] + " " + phrase
def an(a):
    return "an" if a[0] in "aeiou" else "a"
for (es, rs, g, ep, rp, kind) in MV:
    for adj in [None] + DA:
        ea = (adj + " ") if adj else ""
        # singular: "a spin", "a graceful spin" / "footwork", "graceful footwork"
        if kind in ("c", "s"):
            art_ = an(adj or es) + " "
            v(f"{art_}{ea}{es}", with_adj(adj, rs, g, False))
        else:
            v(f"{ea}{es}", with_adj(adj, rs, g, False))
        # plural context
        if kind == "c":
            v(f"{ea}{ep}", with_adj(adj, rp, g, True))
        elif kind == "s":
            v(f"{ea}{ep}", with_adj(adj, rp, g, False))
# large moves
for adj in ("large", "partially realized"):
    v(f"{adj} moves", with_adj(adj, "движения", "n", True))
v("moves", "движения")
# series of steps
PATT = {"square": "квадрату", "circular": "кругу", "triangle": "треугольнику", "figure-eight": "восьмёрке", "intricate": "замысловатому рисунку"}
PATT_EN = {"square": "a square pattern", "circular": "a circular pattern", "triangle": "a triangle pattern",
           "figure-eight": "a figure-eight pattern", "intricate": "an intricate pattern"}
PATT_RU = {"square": "квадратный рисунок", "circular": "круговой рисунок", "triangle": "треугольный рисунок",
           "figure-eight": "рисунок в виде восьмёрки", "intricate": "замысловатый рисунок"}
for k in PATT:
    v(PATT_EN[k], PATT_RU[k])
for n in range(2, 9):
    for adj in [None] + DA:
        ea = (adj + " ") if adj else ""
        r = (adj_genpl(DADJ[adj]) + " ") if adj else ""
        v(f"{NW[n-1]} {ea}steps", CM[n - 1] + " " + r + ("шага" if n < 5 else "шагов"))
p("a series of {1:tr} in {2:tr}", "серия: {1}, рисунок - {2}")
# modifiers of an item
for en, ru in (("mirrored by group members", "зеркально повторяется участниками группы"),
               ("performed in retrograde by group members", "исполняется участниками группы в обратном порядке"),
               ("performed in succession by group members", "исполняется участниками группы по очереди"),
               ("shadowed by group members", "повторяется участниками группы с запаздыванием")):
    p("{1:tr} " + en, "{1} (" + ru + ")")
    v("movement " + en, "движение (" + ru + ")")
p("{1:tr} from the lead", "{1} (у ведущего)")
p("{1:tr} from the follower", "{1} (у ведомого)")
p("{1:tr} of the lead", "{1} ведущего")
p("{1:tr} of the follower", "{1} ведомого")
# "There is ..." sequences
for pre_en, pre_ru in (("There is ", "Движение: "), ("There should be ", "Положение: "), ("First, there is ", "Сначала: "),
                       ("Then there is ", "Затем: "), ("Finally, there is ", "В конце: ")):
    p(f"{pre_en}{{1:tr}}.", pre_ru + "{1}.")
    p(f"{pre_en}{{1:tr}} with {{2:list}}.", pre_ru + "{1}; вместе с ним: {2}.")
    p(f"{pre_en}{{1:list}}.", pre_ru + "{1}.")
# punctuations
for subj_en, subj_ru in (("The dance", "Акценты танца"), ("This section", "Акценты части")):
    p(f"{subj_en} is punctuated by {{1:list}}.", subj_ru + ": {1}.")
    p(f"{subj_en} is punctuated by {{1:list}}, with {{2:list}}.", subj_ru + ": {1}; также: {2}.")
for adj in DA:
    if adj == "repeated":
        continue
    p(f"The {adj} dance is punctuated by {{1:list}}.", f"Характер танца: {DADJ[adj]}; акценты: " + "{1}.")
    p(f"The {adj} dance is punctuated by {{1:list}}, with {{2:list}}.", f"Характер танца: {DADJ[adj]}; акценты: " + "{1}; также: {2}.")
    p(f"This {adj} section is punctuated by {{1:list}}.", f"Характер части: {DADJ[adj]}; акценты: " + "{1}.")
    p(f"This {adj} section is punctuated by {{1:list}}, with {{2:list}}.", f"Характер части: {DADJ[adj]}; акценты: " + "{1}; также: {2}.")
p("The {1:tr} dance is punctuated by {2:list}.", "Характер танца: {1}; акценты: {2}.")
p("The {1:tr} dance is punctuated by {2:list}, with {3:list}.", "Характер танца: {1}; акценты: {2}; также: {3}.")
p("This {1:tr} section is punctuated by {2:list}.", "Характер части: {1}; акценты: {2}.")
p("This {1:tr} section is punctuated by {2:list}, with {3:list}.", "Характер части: {1}; акценты: {2}; также: {3}.")
# moves and positions
p("The {1:made} is one of the fundamental dance moves.", "{1} - одно из основных движений танца.")
p("The {1:made} is one of the fundamental dance positions.", "{1} - одно из основных положений танца.")
p("The {1:made} the fundamental dance position.", "{1} - основное положение танца.")
p("The {1:made} the fundamental dance move.", "{1} - основное движение танца.")
p("The entire dance has a basic movement called the {1:made}.", "Основное движение всего танца называется {1}.")
for n in range(1, 10):
    for kind, forms in (("special position", ("особое положение", "особых положения", "особых положений")),
                        ("specific move", ("определённое движение", "определённых движения", "определённых движений"))):
        e = kind + ("" if n == 1 else "s")
        if n == 1:
            r = {"special position": "одно особое положение", "specific move": "одно определённое движение"}[kind]
        else:
            r = CM[n - 1] + " " + (forms[1] if n < 5 else forms[2])
        v(f"{NW[n-1]} {e}", r)
p("This dance is a refined artform, with {1:list} to be mastered.", "Этот танец - утончённое искусство: нужно освоить {1}.")

# --- dance header
DTYPE = {"sacred": "священный", "social": "общественный", "solo": "сольный", "group": "групповой", "partner": "парный",
         "performance": "сценический", "celebration": "праздничный", "participation": "массовый", "war": "боевой"}
for a, b in itertools.permutations(DTYPE, 2):
    v(f"{a} {b}", f"{DTYPE[a]} {DTYPE[b]}")
p("{1:any} is a {2:tr} dance originating in {3:any}.", "{1} - {2} танец; происхождение: {3}.")
p("{1:any} is a {2:tr} dance for a single pair originating in {3:any}.", "{1} - {2} танец для одной пары; происхождение: {3}.")
for n in range(2, 9):
    p(f"{{1:any}} is a {{2:tr}} dance for {NW[n-1]} pairs originating in {{3:any}}.", "{1} - {2} танец для пар (" + str(n) + "); происхождение: {3}.")
for k, r in DTYPE.items():
    if k in ("war", "participation"):
        p(f"{{1:any}} is a {k} dance originating in {{2:any}}.", f"{{1}} - {r} танец; происхождение: {{2}}.")

# --- accompaniment and performance
for sub_en, sub_ru in ((" as the dancer acts out {3:any}", "; танцор изображает {3}"), (" as the dancers act out {3:any}", "; танцоры изображают {3}"), ("", "")):
    for acc_en, acc_ru in (("a composition of {2:any}", "композиция {2}"), ("{2:any}", "{2}")):
        p(f"The dance is accompanied by {acc_en}{sub_en}.", f"Музыка танца - {acc_ru}{sub_ru}.")
p("The dancers imitate the movement of the {1:np}.", "Танцоры подражают движениям: {1:gen}.")
FORM = {"in a single line": "в одну линию", "in several lines": "в несколько линий", "in a circle": "по кругу", "in a double circle": "по двойному кругу",
        "loosely mingled": "вперемешку", "along a clockwise circle": "по кругу по часовой стрелке",
        "along a counterclockwise circle": "по кругу против часовой стрелки", "along an improvised path": "по импровизированному пути",
        "along an intricate path": "по замысловатому пути"}
TURN = {"turning clockwise": "вращаясь по часовой стрелке", "turning counterclockwise": "вращаясь против часовой стрелки"}
for f, fr in FORM.items():
    v(f, fr)
    for t, tr_ in TURN.items():
        v(f"{f} {t}", f"{fr}, {tr_}")
for t, tr_ in TURN.items():
    v(t, tr_)
SPEED = {"very slowly": "очень медленно", "slowly": "медленно", "slower and slower": "всё медленнее", "faster and faster": "всё быстрее",
         "quickly": "быстро", "very quickly": "очень быстро"}
for sub_en, sub_ru in (("The dancers perform", "Танцоры исполняют танец"), ("The dancer performs", "Танцор исполняет танец")):
    p(f"{sub_en} {{1:tr}}.", sub_ru + ": {1}.")
    p(f"{sub_en} to the {{1:made}} rhythm.", sub_ru + " в ритме {1}.")
    p(f"{sub_en} {{1:tr}}, moving with the music.", sub_ru + ": {1}, двигаясь в такт музыке.")
    p(f"{sub_en} {{1:tr}}, moving to the music's {{2:made}} rhythm.", sub_ru + ": {1}, двигаясь в ритме {2}.")
    for s, sr in SPEED.items():
        p(f"{sub_en} {s} with the music.", f"{sub_ru} {sr}, в такт музыке.")
        p(f"{sub_en} {s} to the music's {{1:made}} rhythm.", f"{sub_ru} {sr}, в ритме {{1}}.")
        p(f"{sub_en} {{1:tr}}, moving {s} with the music.", sub_ru + ": {1}, двигаясь " + sr + " в такт музыке.")
        p(f"{sub_en} {{1:tr}}, moving {s} to the music's {{2:made}} rhythm.", sub_ru + ": {1}, двигаясь " + sr + " в ритме {2}.")
    p(f"{sub_en} loosely mingled, moving with the music.", sub_ru + ": вперемешку, двигаясь в такт музыке.")
    p(f"{sub_en} to the music's {{1:made}} rhythm.", sub_ru + " в ритме {1}.")
# the sections of the music
SEC = [("introduction", "введения", "n"), ("passage", "эпизода", "m"), ("passages", "эпизодов", "pl"), ("theme", "темы", "f"),
       ("verse", "куплета", "m"), ("chorus", "припева", "m"), ("coda", "коды", "f"), ("finale", "финала", "m"),
       ("bridge-passage", "связующего эпизода", "m"), ("synthesis", "синтеза", "m"), ("exposition", "экспозиции", "f"),
       ("recapitulation", "репризы", "f"), ("variations", "вариаций", "pl"),
       ("exposition of the theme", "экспозиции темы", "f"), ("recapitulation of the theme", "репризы темы", "f"),
       ("variations on the theme", "вариаций на тему", "pl"), ("bridge-passages", "связующих эпизодов", "pl"),
       ("verses", "куплетов", "pl"), ("choruses", "припевов", "pl")]
ADJG = {"": {}, "next ": {"m": "следующего", "n": "следующего", "f": "следующей", "pl": "следующих"},
        "first ": {"m": "первого", "n": "первого", "f": "первой", "pl": "первых"}, "second ": {"m": "второго", "n": "второго", "f": "второй", "pl": "вторых"}}
for a_en, a_forms in ADJG.items():
    for s_en, s_ru, g in SEC:
        r = (a_forms[g] + " " if a_forms else "") + s_ru
        c = "со" if r[0] in "свшз" and r[1] not in "аеёиоуыэюя" else "с"
        p(f"The dance begins with the {a_en}{s_en} of the music.", f"Танец начинается {c} {r} музыки.")
        p(f"The dance enters a new section with the {a_en}{s_en} of the music.", f"Новая часть танца начинается {c} {r} музыки.")
# partners
CONT = {"dance closely": "танцуют вплотную", "maintain open contact": "сохраняют открытый контакт", "rarely make contact": "редко соприкасаются"}
INT = {"by pushing together": "сближаясь", "by pulling away": "отстраняясь", "through touch": "касанием",
       "through a light touch": "лёгким касанием", "through visual cues": "зрительными сигналами", "through spoken cues": "словесными сигналами"}
for c, cr in CONT.items():
    for i, ir in INT.items():
        p(f"The partners {c}, communicating intent {i}.", f"Партнёры {cr}, передавая намерение: {ir}.")
p("There are partner changes throughout the dance.", "В танце то и дело меняются партнёры.")
for t_en, t_ru in (("with the lead advancing along the main line of motion", "ведущий идёт вдоль основной линии движения"),
                   ("with the lead advancing against the main line of motion", "ведущий идёт против основной линии движения"),
                   ("with the lead turning out clockwise", "ведущий отходит по часовой стрелке"),
                   ("with the lead turning out counterclockwise", "ведущий отходит против часовой стрелки")):
    p(f"There are partner changes throughout the dance {t_en}.", f"В танце то и дело меняются партнёры: {t_ru}.")

# ======================================================================
# MUSIC (partial)
# ======================================================================
USE = {"during marches and military engagements": "для маршей и военных действий", "to commemorate important events": "для памяти о важных событиях",
       "for entertainment": "для развлечения"}
for k, r in USE.items():
    p(f"{{1:any}} is a form of music used {k} originating in {{2:any}}.", f"{{1}} - музыкальная форма {r}; происхождение: {{2}}.")
p("{1:any} is a devotional form of music originating in {2:any}.", "{1} - религиозная музыкальная форма; происхождение: {2}.")
p("The rules of the form are applied by composers to produce individual pieces of music which can be performed.",
  "Правила формы применяют композиторы, чтобы создавать отдельные музыкальные произведения, которые можно исполнять.")
p("The form guides musicians during improvised performances.", "Форма направляет музыкантов во время импровизированных выступлений.")
# voices
VOICE = [("melody", "мелодию", "мелодии"), ("counterpoint", "контрапункт", "контрапункте"), ("harmony", "гармонию", "гармонии"), ("rhythm", "ритм", "ритме")]
for n in range(1, 5):
    for sub in itertools.combinations(VOICE, n):
        def lst(i):
            names = [x[i] for x in sub]
            return names[0] if n == 1 else ", ".join(names[:-1]) + " и " + names[-1]
        en_names = [x[0] for x in sub]
        en = en_names[0] if n == 1 else ", ".join(en_names[:-1]) + " and " + en_names[-1]
        p(f"The musical voices bring {en}.", f"Голоса ведут: {lst(1)}.")
        p(f"The musical voices cover {en}.", f"Голоса охватывают: {lst(1)}.")
        p(f"The musical voices join in {en}.", f"Голоса объединяются в {lst(2)}.")
        p(f"The musical voices are joined in {en}.", f"Голоса объединены в {lst(2)}.")
p("The musical voices bring melody with harmony.", "Голоса ведут мелодию с гармонией.")
p("The musical voices are purely rhythmic.", "Музыкальные голоса чисто ритмические.")
p("The music is melody and rhythm without harmony.", "В музыке есть мелодия и ритм, но нет гармонии.")
for vb, vr in (("join in", "Голоса объединяются в мелодии и контрапункте, гармонии и ритме."), ("bring", "Голоса ведут: мелодию и контрапункт, гармонию и ритм."),
               ("cover", "Голоса охватывают: мелодию и контрапункт, гармонию и ритм."), ("are joined in", "Голоса объединены в мелодии и контрапункте, гармонии и ритме.")):
    p(f"The musical voices {vb} melody and counterpoint, harmony and rhythm.", vr)
p("{1:any} is a devotional form of music directed toward the worship of {3:any} originating in {2:any}.", "{1} - религиозная музыкальная форма, посвящённая {3}; происхождение: {2}.")
# instruments: "a X", "two X", "one to two X" ...
QW = {"a": "", "two": "два ", "three": "три ", "four": "четыре ", "five": "пять ",
      "one to two": "от одного до двух ", "two to three": "от двух до трёх ", "three to four": "от трёх до четырёх ", "four to five": "от четырёх до пяти "}
for _m in range(5, 10):
    QW[f"one to {NW[_m-1]}"] = f"от одного до {CG[_m-1]} "
QSETS = {1: list(QW), 2: list(QW), 3: ["a", "two", "three", "four", "one to two", "two to three", "three to four"], 4: ["a", "two", "three", "one to two"]}
QD = {q: "" if q == "a" else " (" + "-".join(str(NW.index(x) + 1) for x in q.split(" to ")) + ")" for q in QW}
def inst_tail(k, q_set=None):
    """yields (english, russian) of an instrument list with k items"""
    for qs in itertools.product(q_set or QSETS[k], repeat=k):
        en_items = [f"{q} {{{i}:made}}" for i, q in enumerate(qs, 1)]
        ru_items = ["{%d}" % i + QD[q] for i, q in enumerate(qs, 1)]
        en = en_items[0] if k == 1 else ", ".join(en_items[:-1]) + " and " + en_items[-1]
        ru = ru_items[0] if k == 1 else ", ".join(ru_items[:-1]) + " и " + ru_items[-1]
        yield en, ru
for k in (4, 3, 2, 1):
    for en, ru in inst_tail(k):
        p(f"The music is played on {en}.", f"Музыка исполняется на: {ru}.")
# scale and rhythm
for sub_en, sub_ru in (("It is", "Исполняется"), ("The passage is", "Фрагмент исполняется"), ("Each passage is", "Каждый фрагмент исполняется")):
    for sc_en, sc_ru in (("using the {1:made} scale", "по ладу {1}"), ("without preference for a scale", "без предпочтительного лада")):
        for ry_en, ry_ru in (("", ""), (" and in the {2:made} rhythm", ", ритм {2}"), (" and in free rhythm", ", свободный ритм")):
            p(f"{sub_en} performed {sc_en}{ry_en}.", f"{sub_ru} {sc_ru}{ry_ru}.")
    p(f"{sub_en} performed in the {{1:made}} rhythm.", f"{sub_ru}: ритм {{1}}.")
    p(f"{sub_en} performed in free rhythm.", f"{sub_ru}: свободный ритм.")


# ---- timbre registers (closed table of the exe: instrument sound descriptors)
TIMBRE = {"rugged": "суровый", "warm": "тёплый", "flat": "плоский", "heavy": "тяжёлый", "sonorous": "звучный", "crisp": "чёткий",
  "slicing": "режущий", "gentle": "мягкий", "raucous": "хриплый", "liquid": "текучий", "raspy": "скрипучий", "breezy": "воздушный",
  "shrill": "визгливый", "wispy": "тающий", "dull": "глухой", "rich": "насыщенный", "even": "ровный", "focused": "сосредоточенный",
  "quavering": "дрожащий", "vibrating": "вибрирующий", "fragile": "хрупкий", "eerie": "жуткий", "pure": "чистый", "brittle": "ломкий",
  "strident": "резкий", "piercing": "пронзительный", "harsh": "грубый", "wavering": "колеблющийся", "nasal": "гнусавый", "reedy": "тростниковый",
  "rough": "шершавый", "buzzy": "жужжащий", "full": "полный", "noisy": "шумный", "choppy": "рубленый", "sharp": "острый",
  "evolving": "меняющийся", "steady": "устойчивый", "breathy": "придыхательный", "bright": "яркий", "wobbling": "шаткий", "mellow": "бархатный",
  "ringing": "звонкий", "floating": "парящий", "sweet": "сладкий", "resonant": "гулкий", "sparkling": "искристый", "rippling": "переливчатый",
  "watery": "водянистый", "muddy": "мутный", "dark": "тёмный", "delicate": "нежный", "sparse": "редкий", "graceful": "грациозный",
  "strained": "напряжённый", "broad": "широкий", "fluid": "плавный", "round": "округлый", "thin": "тонкий", "smooth": "гладкий", "strong": "сильный"}
POS = {"low": "нижний", "middle": "средний", "high": "верхний", "top": "высший"}
for pos, pr in POS.items():
    v(f"the {pos} register", f"{pr} регистр")
    for a, ar in TIMBRE.items():
        v(f"the {a} {pos} register", f"{ar} {pr} регистр")
# a name slot as subject would swallow multi-clause sentences ("X covers ..., the Y stays ..."): only "The voice" here
for sub_en, sub_ru in (("The voice", "Голос"),):
    sr = sub_ru[:1].upper() + sub_ru[1:]
    p(f"{sub_en} stays in {{2:tr}}.", f"{sr}: остаётся в регистре - {{2}}.")
    p(f"{sub_en} covers its entire range from {{2:tr}} to {{3:tr}}.", f"{sr}: весь диапазон - от ({{2}}) до ({{3}}).")
    p(f"{sub_en} uses its entire range from {{2:tr}} to {{3:tr}}.", f"{sr}: весь диапазон - от ({{2}}) до ({{3}}).")
    p(f"{sub_en} ranges from {{2:tr}} to {{3:tr}}.", f"{sr}: диапазон - от ({{2}}) до ({{3}}).")
    p(f"{sub_en} is confined to {{2:tr}}.", f"{sr}: ограничен регистром - {{2}}.")
    p(f"{sub_en} covers its entire range.", f"{sr}: весь диапазон.")
    p(f"{sub_en} uses its entire range.", f"{sr}: весь диапазон.")

# ---- performers: roles, behaviours, mood
ROLE = {"does the main melody": "ведёт основную мелодию", "does the counterpoint melody": "ведёт контрапунктную мелодию",
        "does harmony": "ведёт гармонию", "provides the rhythm": "задаёт ритм"}
BEH = {"uses grace notes": "использует форшлаги", "uses mordents": "использует морденты", "makes trills": "играет трели",
       "plays rapid runs": "играет быстрые пассажи", "glides from note to note": "скользит от ноты к ноте", "plays arpeggios": "играет арпеджио",
       "plays staccato": "играет стаккато", "plays legato": "играет легато", "spreads syllables over many notes": "распределяет слоги на много нот",
       "locally improvises": "местами импровизирует", "syncopates": "использует синкопы", "adds fills": "добавляет заполнения",
       "modulates frequently": "часто модулирует", "matches notes and syllables": "согласует ноты и слоги"}
MOOD = {"be energetic": "звучит энергично", "be forceful": "звучит мощно", "feel heroic": "звучит героически", "be made expressively": "звучит выразительно",
  "sparkle": "искрится", "be broad": "звучит широко", "be made sweetly": "звучит нежно", "be strong": "звучит сильно", "be triumphant": "звучит торжествующе", "be graceful": "звучит грациозно",
  "build as it proceeds": "нарастает по ходу", "evoke tears": "вызывает слёзы", "be melancholic": "звучит меланхолично", "feel furious": "звучит яростно",
  "be joyful": "звучит радостно", "be grand": "звучит величественно", "be merry": "звучит весело", "be jumpy": "звучит порывисто",
  "feel playful": "звучит игриво", "feel tender": "звучит нежно", "feel calm": "звучит спокойно", "feel mournful": "звучит скорбно",
  "be made with a light touch": "звучит с лёгким касанием", "feel heavy": "звучит тяжело", "feel mysterious": "звучит таинственно",
  "be stately": "звучит величаво", "be bright": "звучит ярко", "be lively": "звучит оживлённо", "be made with skill": "звучит умело",
  "stress the rhythm": "подчёркивает ритм", "bring a sense of motion": "передаёт ощущение движения", "be made with feeling": "звучит с чувством",
  "feel agitated": "звучит тревожно", "be passionate": "звучит страстно", "be vigorous": "звучит бодро", "be spirited": "звучит задорно",
  "be delicate": "звучит нежно", "be fiery": "звучит пламенно", "build as the performance proceeds": "нарастает по ходу исполнения",
  "perform with a light touch": "играет с лёгким касанием", "perform with skill": "играет умело", "perform with feeling": "играет с чувством",
  "perform sweetly": "играет нежно", "perform expressively": "играет выразительно"}
DYN = {"be in whispered undertones": "звучит шёпотом", "be very soft": "звучит очень тихо", "be soft": "звучит тихо",
       "be moderately soft": "звучит умеренно тихо", "be moderately loud": "звучит умеренно громко", "be loud": "звучит громко",
       "be very loud": "звучит очень громко", "become softer and softer": "становится всё тише", "become louder and louder": "становится всё громче",
       "fade into silence": "затихает до тишины", "start loud then be immediately soft": "начинается громко и сразу стихает"}
TEMPO = {"is at a walking pace": "идёт шагом", "is moderately paced": "идёт в умеренном темпе", "is moderately fast": "идёт умеренно быстро",
         "is fast": "идёт быстро", "is at a free tempo": "идёт в свободном темпе", "is very slow": "идёт очень медленно", "is slow": "идёт медленно",
         "is consistently slowing": "непрерывно замедляется", "is at a hurried pace": "идёт торопливо", "is very fast": "идёт очень быстро",
         "is extremely fast": "идёт предельно быстро", "gradually slows as it comes to an end": "постепенно замедляется к концу",
         "slows down and dies away as it draws to a close": "замедляется и затихает к концу", "accelerates as it proceeds": "ускоряется по ходу",
         "slows and broadens": "замедляется и расширяется", "becomes calmer as the end is approached": "к концу становится спокойнее",
         "becomes frenzied as it proceeds": "по ходу становится неистовым"}
for k, r in ROLE.items(): v(k, r)
for k, r in BEH.items(): v(k, r)
for k, r in MOOD.items():
    v("should " + k, "по замыслу " + r)
    v("tm:" + k, r) if False else None
for k, r in TEMPO.items(): v(k, r)
# performance / passage statements: clause values come from the tables
SUBJ = {"The entire performance": "Всё исполнение", "The entire dance": None}
SECN = [("introduction", "Вступление", "ое"), ("theme", "Тема", "ая"), ("exposition", "Экспозиция", "ая"), ("recapitulation", "Реприза", "ая"),
        ("coda", "Кода", "ая"), ("finale", "Финал", "ый"), ("bridge-passage", "Связующий эпизод", "ый"), ("verse", "Куплет", "ый"),
        ("chorus", "Припев", "ый"), ("synthesis", "Синтез", "ый"), ("passage", "Фрагмент", "ый"), ("series of variations", "Серия вариаций", "ая")]
ORD2 = {"first": ("первое", "первая", "первый"), "second": ("второе", "вторая", "второй")}
subs = [("The entire performance", "Всё исполнение"), ("This passage", "Этот фрагмент"), ("Each passage", "Каждый фрагмент"),
        ("Each of the simple passages", "Каждый из простых фрагментов"), ("The simple passage", "Простой фрагмент"),
        ("Each of the series of variations", "Каждая серия вариаций")]
for en, nom, e in SECN:
    subs.append((f"The {en}", nom))
    for o, forms in ORD2.items():
        adj = forms[{"ое": 0, "ая": 1, "ый": 2}[e]]
        subs.append((f"The {o} {en}", f"{cap(adj)} {nom.lower()}"))
for o, forms in ORD2.items():
    subs += [(f"The {o} simple passage", f"{cap(forms[2])} простой фрагмент"), (f"Each of the {o} simple passages", f"Каждый из {forms[2][:-2]}ых простых фрагментов")]
subs += [("The series of variations", "Серия вариаций")]
# melody contours: "<subject> should always include a rising-falling melody pattern with sharpened fifth degree on the
# fall as well as rapid runs and arpeggios, often include ..." -> clauses in the infinitive after "следует"
ORDW = {"second": "вторая", "third": "третья", "fourth": "четвёртая", "fifth": "пятая", "sixth": "шестая", "seventh": "седьмая"}
for alt_en, alt_ru in (("sharpened", "повышенная"), ("flattened", "пониженная")):
    for o_en, o_ru in ORDW.items():
        v(f"{alt_en} {o_en} degree", f"{alt_ru} {o_ru} ступень")
CONTOUR = {"rising": "восходящий", "falling": "нисходящий", "rising-falling": "восходяще-нисходящий", "falling-rising": "нисходяще-восходящий"}
FREQ = {"": "", "always ": "всегда ", "often ": "часто ", "sometimes ": "иногда "}
ALTS = [("", ""), (" with {1:tr}", " ({1})"), (" with {1:tr} on the rise", " ({1} на подъёме)"), (" with {1:tr} on the fall", " ({1} на спуске)"),
        (" with {1:tr} on the rise and {2:tr} on the fall", " ({1} на подъёме, {2} на спуске)")]
for f_en, f_ru in FREQ.items():
    for c_en, c_ru in CONTOUR.items():
        for a_en, a_ru in ALTS:
            tails = [("", "")] + ([(" with {3:list}", " с приёмами: {3}")] if not a_en else [(" as well as {3:list}", ", а также приёмы: {3}")])
            for t_en, t_ru in tails:
                p(f"{f_en}include a {c_en} melody pattern{a_en}{t_en}", f"{f_ru}включать {c_ru} мелодический рисунок{a_ru}{t_ru}")
for s_en, s_ru in subs:
    p(f"{s_en} should {{1:tr}}.", f"{s_ru} {{1}}.".replace("{1}", "{1}"))
    p(f"{s_en} {{1:tr}}.", f"{s_ru} {{1}}.")
    p(f"{s_en} is to {{1:tr}}.", f"{s_ru} по замыслу {{1}}.")
    p(f"{s_en} should {{1:tr}} and {{2:tr}}.", f"{s_ru} {{2}} и {{1}}.")
    p(f"{s_en} should {{1:tr}}, and it is to {{2:tr}}.", f"{s_ru} {{1}}, а также {{2}}.")
    p(f"{s_en} {{1:tr}}, and it is to {{2:tr}}.", f"{s_ru} {{1}}, а также {{2}}.")
    p(f"{s_en} should {{1:tr}} and {{2:tr}}, and it is to {{3:tr}}.", f"{s_ru} {{2}} и {{1}}, а также {{3}}.")
# moods are keyed "should be x" in the vocabulary of lists, but bare in the clause patterns: add bare keys
for k, r in MOOD.items(): v(k, "по замыслу " + r)
for k, r in DYN.items(): v(k, r)
# these-chords / rhythm naming
p("These chords are named {1:made} and {2:made}.", "Аккорды называются {1} и {2}.")
p("The {1:made} rhythm is a single line with {2:tr}.", "Ритм {1}: одна линия, {2}.")
p("The {1:made} rhythm is a single line with {2:tr} divided into {3:tr} in a {4:any} pattern.", "Ритм {1}: одна линия, {2}, разделённые на {3} по схеме {4}.")
p("The {1:made} rhythm is made from two patterns: the {2:made} (considered the primary) and the {3:made}.", "Ритм {1} состоит из двух рисунков: {2} (основной) и {3}.")
p("The {1:made} rhythm is made from two patterns: the {2:made} and the {3:made}.", "Ритм {1} состоит из двух рисунков: {2} и {3}.")
# beat names: as many as the rhythm has beats (the exe joins them in a list; 8 seen in a world)
for n in range(16, 1, -1):
    en_b = [f"{{{2*i+1}:made}} ({{{2*i+2}:made}})" for i in range(n)]
    en_b[0] = "{1:made} (spoken {2:made})"
    ru_b = [f"{{{2*i+1}}} ({{{2*i+2}}})" for i in range(n)]
    ru_b[0] = "{1} (читается {2})"
    p("The beats are named " + ", ".join(en_b[:-1]) + " and " + en_b[-1] + ".", "Доли называются " + ", ".join(ru_b[:-1]) + " и " + ru_b[-1] + ".")
for n in range(1, 49):
    v(f"{numword(n)} beat" + ("" if n == 1 else "s"), count(n, ("доля", "доли", "долей"), "f"))
    v(f"{numword(n)} bar" + ("" if n == 1 else "s"), count(n, ("такт", "такта", "тактов"), "m"))


# ======================================================================
# MUSIC, second pass: scales, rhythm, registers, structure, performers
# ======================================================================
def numword(n):
    ones = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    tens = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
    if n < 20: return ones[n]
    return tens[n // 10] + ("" if n % 10 == 0 else "-" + ones[n % 10])
def ordsuf(n):
    return f"{n}th" if 10 <= n % 100 <= 20 else f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")

# degrees: "the 4th" / "the 13th (completing the octave)"
for n in range(1, 49):
    v(f"the {ordsuf(n)}", f"{n}-я")
    v(f"the {ordsuf(n)} (completing the octave)", f"{n}-я (замыкает октаву)")
    v(f"{numword(n)} notes", str(n))
p("The degrees selected are {1:list}.", "Выбранные ступени: {1}.")
CHORD = {"trichord": "трихорд", "tetrachord": "тетрахорд", "pentachord": "пентахорд"}
TARGET = {"fundamental perfect fourth division": "основного деления чистой кварты", "semitone octave scale": "полутоновой октавной гаммы",
          "quartertone octave scale": "четвертьтоновой октавной гаммы", "octave scale": "октавной гаммы"}
for c, cr in CHORD.items():
    for t, tr_ in TARGET.items():
        p(f"The {{1:made}} {c} is {{2:list}} degrees of the {t}.", f"{{1}} ({cr}): ступени {{2}} {tr_}.")
SC = {"pentatonic": "пятиступенная", "hexatonic": "шестиступенная", "heptatonic": "семиступенная"}
TAILS = {"two disjoint chords spanning a perfect fifth and a major third": "два раздельных аккорда в чистую квинту и большую терцию",
         "two disjoint chords spanning a tritone and a perfect fourth": "два раздельных аккорда в тритон и чистую кварту",
         "two disjoint chords drawn from the fundamental division of the perfect fourth": "два раздельных аккорда из основного деления чистой кварты",
         "two disjoint chords spanning two perfect fourths": "два раздельных аккорда в две чистые кварты",
         "joined chords spanning a perfect fifth and a perfect fourth": "соединённые аккорды в чистую квинту и чистую кварту",
         "two chords spanning a perfect fifth and a major third": "два аккорда в чистую квинту и большую терцию"}
for sc, scr in SC.items():
    p(f"The {{1:made}} {sc} scale is constructed by selection of degrees from the fundamental scale.", f"Гамма {{1}} ({scr}) строится выбором ступеней из основной гаммы.")
    for t, tr_ in TAILS.items():
        p(f"The {{1:made}} {sc} scale is thought of as {t}.", f"Гамма {{1}} ({scr}) мыслится как {tr_}.")
        p(f"As always, the {{1:made}} {sc} scale is thought of as {t}.", f"Как всегда, гамма {{1}} ({scr}) мыслится как {tr_}.")
p("Scales are conceived of as two chords built using a division of the perfect fourth interval into {1:tr}.",
  "Гаммы мыслятся как два аккорда, построенных на делении чистой кварты; число нот: {1}.")
p("Scales are constructed from {1:tr} dividing the octave.", "Гаммы строятся из нот, делящих октаву; их число: {1}.")
p("Scales are constructed from {1:tr} spaced evenly throughout the octave.", "Гаммы строятся из нот, равномерно распределённых по октаве; их число: {1}.")
for sp, spr in (("semitones", "полутонах"), ("quartertones", "четвертьтонах")):
    p(f"In {sp}, their spacing is roughly {{1:any}}, where 1 is the tonic, O marks the octave and x marks other notes.",
      f"В {spr} расположение примерно такое: {{1}} (1 - тоника, O - октава, x - прочие ноты).")
for en, ru in (("The tonic note is fixed only at the time of performance.", "Тоника определяется только во время исполнения."),
               ("The tonic note is a fixed tone passed from teacher to student.", "Тоника - постоянный тон, передаваемый от учителя к ученику."),
               ("Every note is named.", "Каждая нота имеет название."),
               ("A single note in the fundamental scale is named.", "Одна нота основной гаммы имеет название."),
               ("Preferred notes in the fundamental scale are named.", "Избранные ноты основной гаммы имеют названия."),
               ("After a scale is constructed, notes are named according to degree.", "После построения гаммы ноты называются по ступеням."),
               ("After a scale is constructed, the root note of chords are named.", "После построения гаммы называются основные ноты аккордов."),
               ("The music is broadly layered with chords spanning the range.", "Музыка широко многослойна: аккорды охватывают весь диапазон."),
               ("The music repeats for as long as necessary.", "Музыка повторяется столько, сколько нужно."),
               ("Only one pitch is ever played at a time.", "Одновременно звучит только один тон."),
               ("Only one pitch is ever played at a time in this passage.", "В этом фрагменте одновременно звучит только один тон."),
               ("Never more than an interval sounds at once.", "Одновременно звучит не больше одного интервала."),
               ("Pitches are densely packed in clusters as music moves from chord to chord.", "При переходе от аккорда к аккорду тоны плотно собраны в кластеры."),
               ("This passage features only melodic tones and intervals.", "В этом фрагменте только мелодические тоны и интервалы."),
               ("This passage typically has some sparse chords.", "В этом фрагменте обычно встречаются редкие аккорды."),
               ("Chords are packed close together in dense clusters in this passage.", "В этом фрагменте аккорды плотно сгруппированы в кластеры."),
               ("This passage is richly layered with full chords making use of the available range.", "Этот фрагмент богато насыщен полными аккордами, использующими весь доступный диапазон."),
               ("The rhythm system is fundamentally polyrhythmic.", "Ритмическая система в основе полиритмична."),
               ("The rhythm system is fundamentally polymetric.", "Ритмическая система в основе полиметрична."),
               ("There are always multiple rhythm lines, and each of their bars is played over the same period of time, regardless of the number of beats.",
                "Ритмических линий всегда несколько, и каждый их такт длится одинаково, независимо от числа долей."),
               ("There are always multiple rhythm lines, and the beats are always played together, even if one rhythm line completes (and then repeats) before the other is finished.",
                "Ритмических линий всегда несколько, и доли всегда звучат вместе, даже если одна линия завершается (и повторяется) раньше другой."),
               ("The rhythm lines are thought of as one, without a primary-subordinate relationship, though individual lines can be named.",
                "Ритмические линии мыслятся как одна, без отношения главной и подчинённой, хотя отдельные линии могут иметь названия."),
               ("As stated above, they are to be played in polyrhythm.", "Как сказано выше, их играют в полиритме."),
               ("As stated above, they are to be played in polymeter.", "Как сказано выше, их играют в полиметре."),
               ("The patterns are to be played in the same beat, allowing one to repeat before the other is concluded.",
                "Рисунки играют в одной доле, и один может повториться раньше, чем закончится другой."),
               ("The patterns are to be played over the same period of time, concluding together regardless of beat number.",
                "Рисунки играют за одно и то же время, и они заканчиваются вместе, независимо от числа долей.")):
    p(en, ru)
for n in range(2, 9):
    names = ["{%d:made} (spoken {%d:made})" % (1, 2)] + ["{%d:made} ({%d:made})" % (2 * i + 1, 2 * i + 2) for i in range(1, n)]
    ru_n = ["{%d} (читается {%d})" % (1, 2)] + ["{%d} ({%d})" % (2 * i + 1, 2 * i + 2) for i in range(1, n)]
    en = names[0] if n == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    ru = ru_n[0] if n == 1 else ", ".join(ru_n[:-1]) + " и " + ru_n[-1]
    p(f"The names are {en}.", f"Названия: {ru}.")
p("It is called {1:any}.", "Называется {1}.")
# beat marks
MARKS = [("! marks the primary accent, ", "! - главный акцент, "), ("X marks an accented beat, ", "X - акцентированная доля, "),
         ("` marks a beat as early, ", "` - доля раньше срока, "), ("' marks a beat as late, ", "' - доля позже срока, ")]
for mask in range(16):
    en_m = "".join(MARKS[i][0] for i in range(4) if mask >> i & 1)
    ru_m = "".join(MARKS[i][1] for i in range(4) if mask >> i & 1)
    p("The beat is stressed as follows:{1:any} where " + en_m + "x is a beat, - is silent and | indicates a bar.",
      "Доли акцентируются так:{1} где " + ru_m + "x - доля, - - пауза, | - тактовая черта.")
    p("The beat is stressed as follows:{1:any} where " + en_m + "x is a beat and | indicates a bar.",
      "Доли акцентируются так:{1} где " + ru_m + "x - доля, | - тактовая черта.")
# phrases
PHR = {"short phrases": "короткие фразы", "mid-length phrases": "фразы средней длины", "long phrases": "длинные фразы", "phrases of varied length": "фразы разной длины"}
for k, r in PHR.items(): v(k, r)
for sub, sr in (("The melody", "Мелодия"), ("The counterpoint melody", "Контрапунктная мелодия")):
    p(f"{sub} has {{1:tr}} throughout the form.", f"{sr}: {{1}} по всей форме.")
p("The melody has {1:tr}, while the counterpoint has {2:tr} throughout the form.", "Мелодия: {1}; контрапункт: {2} - по всей форме.")
p("The melody and counterpoint both have {1:tr} throughout the form.", "Мелодия и контрапункт: {1} по всей форме.")
for sub, sr in (("The passage", "Фрагмент"), ("Each passage", "Каждый фрагмент")):
    for where, wr in (("the melody", "в мелодии"), ("the counterpoint melody", "в контрапунктной мелодии"), ("the melody and counterpoint", "в мелодии и контрапункте")):
        p(f"{sub} has {{1:tr}} in {where}.", f"{sr}: {{1}} {wr}.")
    p(f"{sub} has {{1:tr}} in the melody, while the counterpoint has {{2:tr}}.", f"{sr}: в мелодии {{1}}, в контрапункте {{2}}.")
# tempo relations and extra passage predicates
TEMPO.update({"is half the tempo of the last passage": "идёт вдвое медленнее предыдущего фрагмента", "is twice the tempo of the last passage": "идёт вдвое быстрее предыдущего фрагмента",
              "moves more quickly than the last passage": "идёт быстрее предыдущего фрагмента", "is slower than the last passage": "идёт медленнее предыдущего фрагмента",
              "resumes the previous tempo": "возвращается к прежнему темпу", "resumes the original tempo": "возвращается к исходному темпу"})
for k in ("is half the tempo of the last passage", "is twice the tempo of the last passage", "moves more quickly than the last passage",
          "is slower than the last passage", "resumes the previous tempo", "resumes the original tempo"):
    v(k, TEMPO[k])
DYN2 = {"be in whispered undertones": "звучит шёпотом"}
# behaviours as infinitives and as nouns
INF = {"use grace notes": "использовать форшлаги", "use mordents": "использовать морденты", "make trills": "играть трели", "play rapid runs": "играть быстрые пассажи",
       "glide from note to note": "скользить от ноты к ноте", "play arpeggios": "играть арпеджио", "play staccato": "играть стаккато", "play legato": "играть легато",
       "spread syllables over many notes": "распределять слоги на много нот", "locally improvise": "местами импровизировать", "syncopate": "использовать синкопы",
       "add fills": "добавлять заполнения", "modulate frequently": "часто модулировать", "freely adjust the beats": "свободно менять доли",
       "match notes and syllables": "согласовывать ноты и слоги", "alternate tension and repose": "чередовать напряжение и покой"}
NOUN = {"glides": "глиссандо", "grace notes": "форшлаги", "mordents": "морденты", "trills": "трели", "rapid runs": "быстрые пассажи", "arpeggios": "арпеджио",
        "staccato": "стаккато", "legato": "легато", "locally improvisation": "местная импровизация", "free adjustment of the beats": "свободное изменение долей",
        "melismatic phrasing": "мелизматическая фразировка", "syllabic phrasing": "слоговая фразировка", "syncopation": "синкопы", "fills": "заполнения",
        "alternation between tension and repose": "чередование напряжения и покоя", "frequent modulation": "частая модуляция"}
AND_INF = ["match notes and syllables", "alternate tension and repose"]
AND_BEH = ["matches notes and syllables"]
AND_NOUN = ["alternation between tension and repose"]
for k, r in INF.items(): v(k, r)
for k, r in NOUN.items(): v(k, r)
def with_and_items(prefix_en, prefix_ru, suffix_en, suffix_ru, table_and):
    """list pattern + patterns whose last item itself contains ' and ' (the list slot would split it)"""
    p(f"{prefix_en}{{1:list}}{suffix_en}", f"{prefix_ru}{{1}}{suffix_ru}")
    for x in table_and:
        r = V[x]
        p(f"{prefix_en}{{1:list}} and {x}{suffix_en}", f"{prefix_ru}{{1}} и {r}{suffix_ru}")
        p(f"{prefix_en}{x}{suffix_en}", f"{prefix_ru}{r}{suffix_ru}")
        for y in table_and:
            if y != x:
                p(f"{prefix_en}{x} and {y}{suffix_en}", f"{prefix_ru}{r} и {V[y]}{suffix_ru}")
for who_en, who_ru in (("performers", "исполнители"), ("composers and performers", "композиторы и исполнители")):
    with_and_items(f"Throughout, when possible, {who_en} are to ", f"На всём протяжении, по возможности, {who_ru} должны: ", ".", ".", AND_INF)
for k, r in BEH.items(): v(k, r)
with_and_items("The {1:any} always ", "{1} всегда ", ".", ".", AND_BEH) if False else None
# melody clause lists last: the list slot tries many splits, so the cheaper rows go first (250 ms limit per line)
for s_en, s_ru in subs:
    p(f"{s_en} should {{1:list}}.", f"{s_ru}: следует {{1}}.")
p("From beginning to end, when improvising or composing, artists should {1:list}.", "От начала до конца, импровизируя или сочиняя, исполнители должны {1}.")
p("From beginning to end, when improvising or composing, artists should {1:tr}.", "От начала до конца, импровизируя или сочиняя, исполнители должны {1}.")
# passage subjects, second pass
more = []
for s_en, s_ru in more + subs:
    p(f"{s_en} should be performed using {{1:list}}.", f"{s_ru} исполняется с использованием: {{1}}.")
    p(f"{s_en} should be composed and performed using {{1:list}}.", f"{s_ru} сочиняется и исполняется с использованием: {{1}}.")
    for x in AND_NOUN:
        p(f"{s_en} should be performed using {x}.", f"{s_ru} исполняется с использованием: {V[x]}.")
        p(f"{s_en} should be composed and performed using {x}.", f"{s_ru} сочиняется и исполняется с использованием: {V[x]}.")
        p(f"{s_en} should be performed using {{1:list}} and {x}.", f"{s_ru} исполняется с использованием: {{1}} и {V[x]}.")
        p(f"{s_en} should be composed and performed using {{1:list}} and {x}.", f"{s_ru} сочиняется и исполняется с использованием: {{1}} и {V[x]}.")
    for tmpl_en, tmpl_ru in (("{S} should {A} and {T}.", None),):
        pass
    p(f"{s_en} should {{1:tr}} and {{2:tr}}.", f"{s_ru} {{2}} и {{1}}.")
    p(f"{s_en} should {{1:tr}} and {{2:tr}}, and it is to {{3:tr}}.", f"{s_ru} {{2}} и {{1}}, а также {{3}}.")
    p(f"{s_en} {{1:tr}}, and it is to {{2:tr}}.", f"{s_ru} {{1}}, а также {{2}}.")
    p(f"{s_en} is {{1:tr}}, and it is to be in {{2:tr}}.", f"{s_ru} {{1}}.")
# "The {1:any} always should/does ... , should ... and is to ..." (performer, three parts)
RSUB = []
for r, rr in (("singer", "певец"), ("speaker", "чтец"), ("chanter", "певчий")):
    RSUB += [(f"The {r}", cap(rr), True), (f"Each {r}", f"Каждый {rr}", True)]
for s_en, s_ru in (("The {1:made}", "{1}"), ("Each {1:made}", "Каждый {1}")):
    RSUB.append((s_en, s_ru, False))
for s_en, s_ru, _fixed in RSUB:
    p(f"{s_en} always {{2:list}}.", f"{s_ru} всегда {{2}}.")
    p(f"{s_en} always {{2:list}}, should {{3:tr}} and is to {{4:tr}}.", f"{s_ru} всегда {{2}}, {{3}} и {{4}}.")
    p(f"{s_en} always {{2:list}}, should {{3:tr}} as the performance {{4:tr}} and is to {{5:tr}}.", f"{s_ru} всегда {{2}}, {{3}} и {{5}}.")
    p(f"{s_en} always {{2:list}} and should {{3:tr}}.", f"{s_ru} всегда {{2}} и {{3}}.")
    p(f"{s_en} always should {{2:tr}}.", f"{s_ru} всегда {{2}}.")
    p(f"{s_en} always should {{2:tr}} and {{3:list}}.", f"{s_ru} всегда {{2}} и {{3}}.")
    for x in AND_BEH:
        p(f"{s_en} always {x}.", f"{s_ru} всегда {V[x]}.")
        p(f"{s_en} always {{2:list}} and {x}.", f"{s_ru} всегда {{2}} и {V[x]}.")
# parts of the music that are named in prefixes
PARTS = {}
for a_en, a_ru in (("", ("", "", "")), ("first ", ("первый", "первая", "первое")), ("second ", ("второй", "вторая", "второе"))):
    for n_en, n_ru, g in (("introduction", "вступление", 2), ("theme", "тема", 1), ("exposition", "экспозиция", 1), ("recapitulation", "реприза", 1), ("coda", "кода", 1),
                          ("finale", "финал", 0), ("bridge-passage", "связующий эпизод", 0), ("verse", "куплет", 0), ("chorus", "припев", 0),
                          ("synthesis", "синтез", 0), ("passage", "фрагмент", 0), ("series of variations", "серия вариаций", 1)):
        if a_en and n_en == "introduction": adj = a_ru[2]
        else: adj = a_ru[g] if a_en else ""
        v(f"the {a_en}{n_en}", f"{adj + ' ' if adj else ''}{n_ru}")
# registers: clauses as list items
CL = []   # (english tail, russian tail, slots in tail)
clauses = [("stays in {2:tr}", "остаётся в регистре - {2}"), ("covers its entire range", "весь диапазон"),
           ("covers its entire range from {2:tr} to {3:tr}", "весь диапазон - от ({2}) до ({3})"),
           ("uses its entire range from {2:tr} to {3:tr}", "весь диапазон - от ({2}) до ({3})"),
           ("uses its entire range", "весь диапазон"),
           ("ranges from {2:tr} to {3:tr}", "диапазон - от ({2}) до ({3})"), ("is confined to {2:tr}", "ограничен регистром - {2}")]
ROLES = {"singer": "певца", "speaker": "чтеца", "chanter": "певчего"}
ROLES_PL = {"singer": "певцов", "speaker": "чтецов", "chanter": "певчих"}
subjects = []
for r, rr in ROLES.items():
    subjects += [(f"The {r}'s voice", f"Голос {rr}"), (f"the {r}'s voice", f"голос {rr}")]
    subjects += [(f"Each of the {r}s' voices", f"Каждый из голосов {ROLES_PL[r]}"), (f"each of the {r}s' voices", f"каждый из голосов {ROLES_PL[r]}")]
subjects += [("The voice", "Голос"), ("the voice", "голос"), ("The {1:made} voice", "Голос {1}"), ("the {1:made} voice", "голос {1}"),
             ("Each of the {1:made} voices", "Каждый из голосов {1}"), ("each of the {1:made} voices", "каждый из голосов {1}"),
             ("The {1:made}", "{1}"), ("the {1:made}", "{1}"), ("Each of the {1:made}", "Каждый из {1}"), ("each of the {1:made}", "каждый из {1}")]
MC_POS = len(PAT)
for sub_en, sub_ru in subjects:
    for ce, cr in clauses:
        p(f"{sub_en} {ce}.", f"{sub_ru}: {cr}.")   # one clause per sentence: a clause without the full stop would let a name slot swallow the next clause
        if sub_en[0].isupper():
            p(f"In {{9:tr}}, {sub_en[0].lower()}{sub_en[1:]} {ce}.", f"{{9}}: {sub_ru[0].lower()}{sub_ru[1:]}: {cr}.")
        else:
            p(f"In {{9:tr}}, {sub_en} {ce}.", f"{{9}}: {sub_ru}: {cr}.")
# (a sentence made of translatable clauses is handled by the catch-all {1:list}. in data/patterns_last.tsv)
_before = len(PAT)
# multi-clause range sentences ("The A covers ..., the B stays in ... and each of the C ranges ...").
# Listed explicitly (before the one-clause patterns would let a name slot swallow the next clause); up to three clauses.
MC = [("stays in {a:tr}", "остаётся в регистре - {a}", 1), ("covers its entire range", "весь диапазон", 0),
      ("covers its entire range from {a:tr} to {b:tr}", "весь диапазон - от ({a}) до ({b})", 2),
      ("ranges from {a:tr} to {b:tr}", "диапазон - от ({a}) до ({b})", 2), ("is confined to {a:tr}", "ограничен регистром - {a}", 1)]
FIRST = [("The {n:made}", "{n}"), ("Each of the {n:made}", "каждый из {n}")]
LATER = [("the {n:made}", "{n}"), ("each of the {n:made}", "каждый из {n}")]
def mc_clause(subj, cl, ids):
    """ids = iterator of fresh slot numbers; returns (en, ru)"""
    sen, sru = subj; cen, cru, nslots = cl
    n = next(ids); en = sen.replace("{n:made}", "{%d:made}" % n); ru = sru.replace("{n}", "{%d}" % n)
    ce, cr = cen, cru
    for name in ("a", "b")[:nslots]:
        k = next(ids); ce = ce.replace("{%s:tr}" % name, "{%d:tr}" % k); cr = cr.replace("{%s}" % name, "{%d}" % k)
    return f"{en} {ce}", f"{ru}: {cr}"
for k_clauses in (3, 2):
    pools = [FIRST] + [LATER] * (k_clauses - 1)
    for combo in itertools.product(*[[(sj, cl) for sj in pool for cl in MC] for pool in pools]):
        ids = itertools.count(1)
        parts = [mc_clause(sj, cl, ids) for sj, cl in combo]
        en = parts[0][0]; ru = parts[0][1]
        for i in range(1, k_clauses):
            sep_en = " and " if i == k_clauses - 1 else ", "
            sep_ru = " и " if i == k_clauses - 1 else ", "
            en += sep_en + parts[i][0]; ru += sep_ru + parts[i][1]
        p(en + ".", ru + ".")
_mc = PAT[_before:]; del PAT[_before:]; PAT[MC_POS:MC_POS] = _mc
# voiced by
for k, r in (("melody", "мелодия"), ("counterpoint", "контрапункт"), ("harmony", "гармония"), ("rhythm", "ритм")):
    p(f"the {k} of the {{1:made}}", f"{r} {{1}}")
# fixed item counts: a {list} slot would first try the whole text as one item and the name slot would swallow it
for s_en, s_ru in subs + more:
    v(s_en, s_ru)
for n in range(5, 0, -1):
    sl = [f"{{{i+1}:tr}}" for i in range(n)]
    en_l = sl[0] if n == 1 else ", ".join(sl[:-1]) + " and " + sl[-1]
    ru_l = "; ".join(f"{{{i+1}}}" for i in range(n))
    p("{0:tr} is voiced by " + en_l + ".", "{0} озвучивают: " + ru_l + ".")
# structure
STRUCT_N = [("introduction", "вступление", "n", "вступления", "вступлений"), ("theme", "тема", "f", "темы", "тем"), ("exposition of the theme", "экспозиция темы", "f", "экспозиции темы", "экспозиций темы"),
            ("recapitulation of the theme", "реприза темы", "f", "репризы темы", "реприз темы"), ("coda", "кода", "f", "коды", "код"),
            ("finale", "финал", "m", "финала", "финалов"), ("bridge-passage", "связующий эпизод", "m", "связующего эпизода", "связующих эпизодов"),
            ("verse", "куплет", "m", "куплета", "куплетов"), ("chorus", "припев", "m", "припева", "припевов"), ("passage", "фрагмент", "m", "фрагмента", "фрагментов"),
            # exe: [count] [lengthy|brief] [unrelated] passage(s)
            ("unrelated passage", "несвязанный фрагмент", "m", "несвязанных фрагмента", "несвязанных фрагментов"),
            ("synthesis of previous passages", "синтез предыдущих фрагментов", "m", "синтеза предыдущих фрагментов", "синтезов предыдущих фрагментов"),
            ("exposition of the first theme", "экспозиция первой темы", "f", "экспозиции первой темы", ""), ("exposition of the second theme", "экспозиция второй темы", "f", "экспозиции второй темы", ""),
            ("series of variations on the theme", "серия вариаций на тему", "f", "серии вариаций на тему", "серий вариаций на тему")]
MODS = {"": None, "brief ": ("краткий", "краткая", "краткое"), "lengthy ": ("длинный", "длинная", "длинное"), "first ": ("первый", "первая", "первое"), "second ": ("второй", "вторая", "второе")}
GI = {"m": 0, "f": 1, "n": 2}
for en, nom, g, gs, gp in STRUCT_N:
    for m_en, m_ru in MODS.items():
        if m_ru and en.startswith(("exposition", "recapitulation", "synthesis", "series")) and m_en in ("first ", "second "): continue
        ru = nom
        if m_ru:
            ru = m_ru[GI[g]] + " " + nom
        v(art(m_en + en), ru)
        v("another " + m_en + en, "ещё " + ru) if False else None
    v("another " + en, {"m": "ещё один ", "f": "ещё одна ", "n": "ещё одно "}[g] + nom)
    v("another lengthy " + en, {"m": "ещё один длинный ", "f": "ещё одна длинная ", "n": "ещё одно длинное "}[g] + nom) if False else None
# plural counts of passages / series
PADJ = {"": "", "lengthy ": "длинных ", "brief ": "кратких ", "unrelated ": "несвязанных ", "lengthy unrelated ": "длинных несвязанных ", "brief unrelated ": "кратких несвязанных ", "simple ": "простых ", "first simple ": "первых простых ", "second simple ": "вторых простых "}
for ae, ar in PADJ.items():
    for a in range(1, 9):
        for b in range(a + 1, 10):
            if b - a <= 3:
                v(f"{NW[a-1]} to {NW[b-1]} {ae}passages", f"от {CG[a-1]} до {CG[b-1]} {ar}фрагментов")
                v(f"another {NW[a-1]} to {NW[b-1]} {ae}passages", f"ещё от {CG[a-1]} до {CG[b-1]} {ar}фрагментов")
    for n in range(2, 10):
        r = ar if n >= 5 else ar.replace("ых ", "ых ")
        v(f"{NW[n-1]} {ae}passages", CM[n - 1].replace("два", "два") + " " + ar + ("фрагмента" if n < 5 else "фрагментов"))
        v(f"another {NW[n-1]} {ae}passages", "ещё " + CM[n - 1] + " " + ar + ("фрагмента" if n < 5 else "фрагментов"))
for a in range(1, 9):
    for b in range(a + 1, 10):
        if b - a <= 3:
            v(f"{NW[a-1]} to {NW[b-1]} series of variations on the theme", f"от {'одной' if a == 1 else CG[a-1]} до {CG[b-1]} серий вариаций на тему")
            v(f"another {NW[a-1]} to {NW[b-1]} series of variations on the theme", f"ещё от {'одной' if a == 1 else CG[a-1]} до {CG[b-1]} серий вариаций на тему")
v("a series of variations on the theme", "серия вариаций на тему")
for t_en, t_ru in (("one times", "один раз"), ("two times", "два раза"), ("three times", "три раза"), ("four times", "четыре раза"), ("five times", "пять раз"), ("six times", "шесть раз"),
                   ("up to two times", "до двух раз"), ("up to three times", "до трёх раз"), ("up to four times", "до четырёх раз"), ("up to five times", "до пяти раз"), ("up to six times", "до шести раз")):
    v(t_en, t_ru)
    p("{1:tr} all repeated " + t_en, "{1}, всё повторяется: " + t_ru)
    p("{1:tr} possibly all repeated " + t_en, "{1}, возможно, всё повторяется: " + t_ru)
p("{1:tr} possibly all repeated", "{1}, возможно, всё повторяется")
p("{1:tr} all repeated", "{1}, всё повторяется")
for kind_en, kind_ru in (("has a well-defined multi-passage structure", "имеет чётко выстроенную многочастную структуру"), ("has a simple structure", "имеет простую структуру"),
                         ("has the following structure", "имеет такую структуру")):
    # fixed item counts: a {list} slot would try the whole (long) list as one translatable piece, which explodes
    for n in range(10, 0, -1):
        sl_en = [f"{{{i+1}:tr}}" for i in range(1, n + 1)]
        en_l = sl_en[0] if n == 1 else ", ".join(sl_en[:-1]) + " and " + sl_en[-1]
        ru_l = "; ".join(f"{{{i+1}}}" for i in range(1, n + 1))
        p(f"{{1:any}} {kind_en}: {en_l}.", f"{{1}} {kind_ru}: {ru_l}.")
# dance: lists of three or more adjectives; leads and followers
for a in DA:
    if a != "repeated":
        v(a, DADJ[a])
p("The dance is {1:list}.", "Характер танца: {1}.")
p("This section is {1:list}.", "Характер части: {1}.")
p("The {1:tr} {2:tr} dance is punctuated by {3:list}.", "Характер танца: {1}, {2}; акценты: {3}.")
p("The {1:tr} {2:tr} dance is punctuated by {3:list}, with {4:list}.", "Характер танца: {1}, {2}; акценты: {3}; также: {4}.")
p("This {1:tr} {2:tr} section is punctuated by {3:list}.", "Характер части: {1}, {2}; акценты: {3}.")
p("This {1:tr} {2:tr} section is punctuated by {3:list}, with {4:list}.", "Характер части: {1}, {2}; акценты: {3}; также: {4}.")
p("the {1:tr} of the follower", "{1} ведомого")
p("the {1:tr} of the lead", "{1} ведущего")
# formation + path
for f1 in ("in a single line", "in several lines", "in a circle", "in a double circle"):
    for f2 in ("along an improvised path", "along an intricate path"):
        v(f"{f1} {f2}", f"{FORM[f1]}, {FORM[f2]}")
        for t, tr_ in TURN.items():
            pass
for f1 in ("in several lines", "in a circle", "in a double circle", "in a single line"):
    for t, tr_ in TURN.items():
        for f2 in ("along an improvised path", "along an intricate path"):
            v(f"{f1} {t} {f2}", f"{FORM[f1]}, {tr_}, {FORM[f2]}")
# performers
RN = {"singer": ("певец", "певца", "певцов", "m"), "speaker": ("чтец", "чтеца", "чтецов", "m"), "chanter": ("певчий", "певчих", "певчих", "m")}
for r, forms in RN.items():
    v(f"a {r}", forms[0]); v(f"A {r}", cap(forms[0]))
    for n in range(2, 10):
        pl = count(n, forms[:3], "m") if r != "chanter" else f"{CM[n-1]} певчих"
        v(f"{NW[n-1]} {r}s", pl); v(f"{cap(NW[n-1])} {r}s", cap(pl))
        for m in range(n + 1, 10):
            v(f"{NW[n-1]} to {NW[m-1]} {r}s", f"от {CG[n-1]} до {CG[m-1]} {forms[2]}")
            v(f"{cap(NW[n-1])} to {NW[m-1]} {r}s", f"От {CG[n-1]} до {CG[m-1]} {forms[2]}")
    for m in range(2, 10):
        v(f"One to {NW[m-1]} {r}s", f"От одного до {CG[m-1]} {forms[2]}")
WHAT = [("nonsensical words and sounds", "бессмысленные слова и звуки"), ("a composition of The {7:any}", "композицию The {7}"),
        ("The {7:any}", "The {7}"), ("the words of The {7:any}", "слова The {7}")]
tails = [("", "")]
for k, qset in ((1, list(QW)), (2, ["a", "two", "three", "one to two", "one to six"]), (3, ["a", "two", "three"])):
    for en, ru in inst_tail(k, qset):
        en = en.replace("{1:", "{11:").replace("{2:", "{12:").replace("{3:", "{13:")
        ru = ru.replace("{1}", "{11}").replace("{2}", "{12}").replace("{3}", "{13}")
        tails.append((f" while the music is played on {en}", f"; музыка исполняется на: {ru}"))
for verb, vr in (("recites", "декламирует"), ("recite", "декламируют")):
    for w_en, w_ru in WHAT:
        for t_en, t_ru in reversed(tails):
            p(f"{{1:tr}} {verb} {w_en}{t_en}.", f"{{1}} {vr}: {w_ru}{t_ru}.")
p("{1:tr} recites The {2:any}", "")
PAT[:] = [x for x in PAT if x[1] != ""]

# ---------- output ----------
out = ["# art forms: poetic, musical and dance forms (generated by work/gen_artforms.py; do not edit by hand)"]
out += [f"{k}\t{r}" for k, r in V.items()]
out += [f"{a}\t{b}" for a, b in PAT]
open("data/patterns_artforms.tsv", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print(len(V), "vocabulary,", len(PAT), "patterns")
