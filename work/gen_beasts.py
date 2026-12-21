# Procedural creature descriptions (forgotten beasts, titans, demons, night creatures, experiments, angels).
# Source: scripts/generators/creatures/shared_info.lua (build_description) and creatures.lua.
# Run from the project root with the project venv (pymorphy3 declines the animal nouns):
#   ./.toolchain/venv/Scripts/python.exe work/gen_beasts.py
# Writes: data/lex/l027_beasts.tsv   animals missing from the lexicon + size/tweak adjectives
#         data/m1/sb_beasts.tsv      named tables (@bmat, @bhas, @badd, @bcolor ...)
#         data/patterns_beasts.tsv   sentence patterns
#         work/beast_sents.txt       random English sentences composed the way the Lua does (sampler)
import glob, os, random, re, sys

sys.stdout.reconfigure(encoding="utf-8")
import pymorphy3

morph = pymorphy3.MorphAnalyzer()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LUA = "D:/steam/steamapps/common/Dwarf Fortress 975370/data/vanilla/vanilla_procedural/scripts/generators/"
RAWS = "D:/steam/steamapps/common/Dwarf Fortress 975370/data/vanilla/"

# ---------------------------------------------------------------- lexicon: animals and adjectives
# English base animal (rcp.lua name_string) -> (Russian, gender+animacy). Words in the Russian string: a leading "="
# keeps a word as it is, "a-b" declines both halves, an adjective before the head agrees with it.
NEW_ANIMALS = {
    "blob": ("клякса", "fa"), "quadruped": ("!четвероногое", "na"), "humanoid": ("гуманоид", "ma"),
    "silverfish": ("чешуйница", "fa"), "mayfly": ("подёнка", "fa"), "stonefly": ("веснянка", "fa"),
    "earwig": ("уховёртка", "fa"), "cricket": ("сверчок", "ma"), "stick insect": ("палочник", "ma"),
    "cockroach": ("таракан", "ma"), "aphid": ("тля", "fa"), "cicada": ("цикада", "fa"),
    "assassin bug": ("клоп-убийца", "ma"), "wasp": ("оса", "fa"), "bee": ("пчела", "fa"), "hornet": ("шершень", "ma"),
    "tiger beetle": ("жук-скакун", "ma"), "ladybug": ("божий коровка", "fa"), "weevil": ("долгоносик", "ma"),
    "darkling beetle": ("жук-чернотелка", "ma"), "click beetle": ("жук-щелкун", "ma"),
    "scarab beetle": ("жук-скарабей", "ma"), "stag beetle": ("жук-олень", "ma"), "dung beetle": ("навозный жук", "ma"),
    "rhinoceros beetle": ("жук-носорог", "ma"), "rove beetle": ("жук-стафилин", "ma"),
    "snakefly": ("верблюдка", "fa"), "lacewing": ("златоглазка", "fa"),
    "antlion larva": ("личинка =муравьиного =льва", "fa"), "flea": ("блоха", "fa"), "scorpionfly": ("скорпионница", "fa"),
    "caddisfly": ("ручейник", "ma"), "butterfly": ("бабочка", "fa"), "caterpillar": ("гусеница", "fa"),
    "maggot": ("опарыш", "ma"), "spider": ("паук", "ma"), "tarantula": ("тарантул", "ma"), "scorpion": ("скорпион", "ma"), "mite": ("клещик", "ma"),
    "shrimp": ("креветка", "fa"), "lobster": ("омар", "ma"), "nematode": ("нематода", "fa"),
    "earthworm": ("дождевой червь", "ma"), "bristleworm": ("многощетинковый червь", "ma"),
    "ribbon worm": ("немертина", "fa"), "flat worm": ("плоский червь", "ma"), "frog": ("лягушка", "fa"),
    "salamander": ("саламандра", "fa"), "newt": ("тритон", "ma"), "crocodile": ("крокодил", "ma"), "gecko": ("геккон", "ma"),
    "monitor": ("варан", "ma"), "serpent": ("змея", "fa"), "viper": ("гадюка", "fa"), "cobra": ("кобра", "fa"),
    "turtle": ("черепаха", "fa"), "tortoise": ("сухопутный черепаха", "fa"), "pterosaur": ("птерозавр", "ma"),
    "sauropod": ("завропод", "ma"), "theropod": ("теропод", "ma"), "iguanodont": ("игуанодонт", "ma"),
    "hadrosaurid": ("гадрозавр", "ma"), "stegosaurid": ("стегозавр", "ma"), "ceratopsid": ("цератопс", "ma"),
    "ankylosaurid": ("анкилозавр", "ma"), "grouse": ("тетерев", "ma"), "quail": ("перепел", "ma"),
    "pheasant": ("фазан", "ma"), "gull": ("чайка", "fa"), "grebe": ("поганка", "fa"), "petrel": ("буревестник", "ma"),
    "pelican": ("пеликан", "ma"), "stork": ("аист", "ma"), "flamingo": ("=фламинго", "ma"), "falcon": ("сокол", "ma"),
    "condor": ("кондор", "ma"), "harrier": ("лунь", "ma"), "hawk": ("ястреб", "ma"), "kite": ("коршун", "ma"),
    "crane": ("журавль", "ma"), "dove": ("голубка", "fa"), "pigeon": ("голубь", "ma"), "parrot": ("попугай", "ma"),
    "cockatoo": ("=какаду", "ma"), "cuckoo": ("кукушка", "fa"), "owl": ("сова", "fa"), "nightjar": ("козодой", "ma"),
    "swift": ("стриж", "ma"), "hummingbird": ("=колибри", "ma"), "kingfisher": ("зимородок", "ma"),
    "quetzal": ("кетцаль", "ma"), "toucan": ("тукан", "ma"), "woodpecker": ("дятел", "ma"), "lyrebird": ("лирохвост", "ma"),
    "thornbill": ("шипоклюв", "ma"), "honeyeater": ("медосос", "ma"), "fantail": ("веерохвостка", "fa"),
    "shrike": ("сорокопут", "ma"), "jay": ("сойка", "fa"), "kinglet": ("королёк", "ma"), "lark": ("жаворонок", "ma"),
    "swallow": ("ласточка", "fa"), "martin": ("городской ласточка", "fa"), "warbler": ("славка", "fa"),
    "thrush": ("дрозд", "ma"), "oxpecker": ("волоклюй", "ma"), "starling": ("скворец", "ma"),
    "mockingbird": ("пересмешник", "ma"), "nuthatch": ("поползень", "ma"), "tanager": ("танагра", "fa"),
    "cardinal": ("кардинал", "ma"), "bunting": ("овсянка", "fa"), "finch": ("зяблик", "ma"), "titmouse": ("синица", "fa"),
    "chickadee": ("гаичка", "fa"), "waxwing": ("свиристель", "ma"), "flycatcher": ("мухоловка", "fa"),
    "anteater": ("муравьед", "ma"), "squirrel": ("белка", "fa"), "marmot": ("сурок", "ma"), "gopher": ("суслик", "ma"),
    "mouse": ("мышь", "fa"), "lemur": ("лемур", "ma"), "loris": ("=лори", "ma"), "monkey": ("обезьяна", "fa"),
    "ape": ("человекообразный обезьяна", "fa"), "shrew": ("землеройка", "fa"), "mole": ("крот", "ma"),
    "fruit bat": ("плодоядный летучий мышь", "fa"), "otter": ("выдра", "fa"), "bear": ("медведь", "ma"),
    "panther": ("пантера", "fa"), "civet": ("циветта", "fa"), "mammoth": ("мамонт", "ma"), "zebra": ("зебра", "fa"),
    "hippopotamus": ("бегемот", "ma"), "camel": ("верблюд", "ma"), "antelope": ("антилопа", "fa"), "bison": ("бизон", "ma"),
    "buffalo": ("буйвол", "ma"),
    # name_string values the first sentence ("A huge snake.") still lacked
    "armless biped": ("безрукий !двуногое", "na"), "decapod": ("!десятиногое", "na"), "hexapod": ("!шестиногое", "na"),
    "octopod": ("!восьминогое", "na"), "primate": ("примат", "ma"), "snake": ("змея", "fa"), "wyrm": ("змий", "ma"),
}
NEW_ANIMALS = {k: v for k, v in NEW_ANIMALS.items() if v}
PLURALS = {"mouse": "mice", "antlion larva": "antlion larvae", "loris": "lorises", "fly": "flies", "hippopotamus": "hippopotamuses",
           "quail": "quails", "grouse": "grouse", "bison": "bison", "swift": "swifts", "mite": "mites"}
CASES = ["nomn", "gent", "datv", "accs", "ablt", "loct"]


def noun_forms(word, gender, anim):
    """12 forms of one noun: six singular, six plural."""
    g = {"m": "masc", "f": "femn", "n": "neut"}[gender]
    cand = [p for p in morph.parse(word) if p.tag.POS == "NOUN" and p.tag.case == "nomn" and p.tag.number == "sing"
            and p.tag.gender == g]
    if not cand:  # убийца: masculine, declines like a feminine -а noun
        cand = [p for p in morph.parse(word) if p.tag.POS == "NOUN" and p.tag.case == "nomn" and p.tag.number == "sing"]
    if not cand:
        return regular_masc(word, anim) if gender == "m" else None
    p = cand[0]
    out = []
    for num in ("sing", "plur"):
        row = []
        for c in CASES:
            c2 = "gent" if c == "accs" and anim and (num == "plur" or gender == "m") else ("nomn" if c == "accs" and (num == "plur" or gender != "f") else c)
            f = p.inflect({num, c2})
            if f is None:
                return regular_masc(word, anim) if gender == "m" else None
            row.append(f.word)
        out += row
    return out


def regular_masc(w, anim):
    """Masculine noun pymorphy does not know (завропод, кетцаль, волоклюй): hard, -ь or -й stem."""
    if w.endswith("ь"):
        st, sg, pl = w[:-1], ["ь", "я", "ю", "я", "ем", "е"], ["и", "ей", "ям", "ей", "ями", "ях"]
    elif w.endswith("й"):
        st, sg, pl = w[:-1], ["й", "я", "ю", "я", "ем", "е"], ["и", "ев", "ям", "ев", "ями", "ях"]
    else:
        st, sg, pl = w, ["", "а", "у", "а", "ом", "е"], ["ы", "ов", "ам", "ов", "ами", "ах"]
    if not anim:
        sg[3], pl[3] = sg[0], pl[0]
    else:
        pass
    return [st + e for e in sg + pl]


def adj_forms(word, gender, anim):
    g = {"m": "masc", "f": "femn", "n": "neut"}[gender]
    cand = [p for p in morph.parse(word) if p.tag.POS == "ADJF" and p.tag.case == "nomn" and p.tag.number == "sing" and p.tag.gender == "masc"]
    if not cand:
        raise SystemExit("unknown adjective " + word)
    p = cand[0]
    out = []
    for num in ("sing", "plur"):
        row = []
        for c in CASES:
            c2 = "gent" if c == "accs" and anim and (num == "plur" or gender == "m") else ("nomn" if c == "accs" and (num == "plur" or gender != "f") else c)
            tags = {num, c2} | ({g} if num == "sing" else set())
            f = p.inflect(tags)
            row.append(f.word)
        out += row
    return out


def decline(spec, gcode):
    gender, anim = gcode[0], gcode[1] == "a"
    if spec.startswith("!"):  # neuter noun made of an adjective (четвероногое)
        base = spec[1:-2]
        sg = [base + e for e in ("ое", "ого", "ому", "ое", "им", "ом")]
        pl = [base + e for e in ("ие", "их", "им", "их", "ими", "их")]
        return sg + pl
    words = spec.split(" ")
    if all(w.startswith("=") for w in words):
        return [" ".join(w[1:] for w in words)] * 12
    head = max(i for i, w in enumerate(words) if not w.startswith("="))
    cols = []
    for i, w in enumerate(words):
        if w.startswith("="):
            cols.append([w[1:]] * 12)
            continue
        if w.startswith("!"):  # head noun made of an adjective (безрукое двуногое)
            cols.append(decline(w, gcode))
            continue
        parts = w.split("-")
        if i == head:
            fl = [noun_forms(x, gender, anim) for x in parts]
        else:
            fl = [adj_forms(x, gender, anim) for x in parts]
        if any(f is None for f in fl):
            raise SystemExit(f"cannot decline {w} ({spec})")
        cols.append(["-".join(f[k] for f in fl) for k in range(12)])
    return [" ".join(c[k] for c in cols) for k in range(12)]


def fixed_forms(spec):
    return [spec[1:]] * 12


def load_existing():
    nouns, mods = {}, {}
    for f in [ROOT + "/data/lexicon.tsv"] + sorted(glob.glob(ROOT + "/data/lex/*.tsv")):
        if f.endswith("l027_beasts.tsv"):
            continue
        for l in open(f, encoding="utf-8"):
            p = l.rstrip("\n").split("\t")
            if p[0] == "n" and len(p) >= 5:
                nouns[p[1]] = p
            if p[0] in ("a", "g"):
                mods[p[1]] = p
    return nouns, mods


EXIST_N, EXIST_M = load_existing()

# size words (build_description) and tweak adjectives (tweaks[..].adj)
ADJ = {
    "great": "огромный", "gigantic": "гигантский", "towering": "исполинский", "enormous": "громадный",
    "huge": "колоссальный", "very large": "очень большой", "large": "большой", "very small": "очень маленький",
    "small": "маленький",
    "eyeless": "безглазый", "one-eyed": "одноглазый", "three-eyed": "трёхглазый", "beakless": "бесклювый",
    "noseless": "безносый", "skinless": "бескожий", "hairy": "волосатый", "feathered": "пернатый", "scaly": "чешуйчатый",
    "fleshy": "мясистый", "armored": "панцирный", "six-legged": "шестиногий", "eight-legged": "восьминогий",
}


def english_plural(w):
    if w in PLURALS:
        return PLURALS[w]
    if w.endswith("y") and w[-2] not in "aeiou":
        return w[:-1] + "ies"
    if w.endswith(("s", "x", "ch", "sh")):
        return w + "es"
    if w.endswith("fly") or w.endswith("ly"):
        return w[:-1] + "ies"
    return w + "s"


raw_pl = {}
rn = ROOT + "/build/raw_names.tsv"
if os.path.exists(rn):
    for l in open(rn, encoding="utf-8"):
        f = l.rstrip("\n").split("\t")
        if len(f) > 2 and f[2] and f[0] in ("creature", "plant", "item", "material"):
            raw_pl.setdefault(f[1], set()).add(f[2])


def build_lexicon():
    L = ["# generated by work/gen_beasts.py: do not edit by hand",
         "# animals of rcp.lua (name_string) that the lexicon lacked, and the size / tweak adjectives of build_description"]
    for en, (ru, gc) in NEW_ANIMALS.items():
        if en in EXIST_N:
            continue
        forms = decline(ru, gc)
        pl = english_plural(en)
        if en in raw_pl and pl not in raw_pl[en]:
            pl = sorted(raw_pl[en])[0]
        if pl == en:
            pl = ""
        L.append("\t".join(["n", en, pl, gc, "|".join(forms)]))
    for en, ru in ADJ.items():
        if en in EXIST_M:
            continue
        L.append(f"a\t{en}\t{ru}")
    return L


# ---------------------------------------------------------------- tables (dict rows "@name:en<TAB>ru")
TABLES = {}  # name -> ordered dict en -> ru


def T(name):
    return TABLES.setdefault(name, {})


# composed of <material>: ru is "из <genitive>"
MAT_FIXED = {
    "ash": "из пепла", "mud": "из грязи", "vomit": "из рвоты", "salt": "из соли", "grime and filth": "из грязи и копоти",
    "snow": "из снега", "water": "из воды", "steam": "из пара", "flame": "из пламени", "amber": "из янтаря",
    "coral": "из коралла", "green glass": "из зелёного стекла", "clear glass": "из прозрачного стекла",
    "crystal glass": "из хрусталя", "charcoal": "из древесного угля", "coke": "из кокса", "solid salt": "из твёрдой соли",
    "ice": "из льда",
}
NATIVE = {"native gold": "из самородного золота", "native silver": "из самородного серебра",
          "native copper": "из самородной меди", "native platinum": "из самородной платины",
          "native aluminum": "из самородного алюминия", "raw adamantine": "из необработанного адамантина"}


def inorganic_adjs():
    """STATE_NAME_ADJ of the solid state of every stone, soil, gem and metal (post_mat_adj of inorganic_option_fill)."""
    out = []
    for f in sorted(glob.glob(RAWS + "vanilla_materials/objects/inorganic_*.txt")):
        for l in open(f, encoding="utf-8", errors="replace"):
            for st, a in re.findall(r"\[STATE_NAME_ADJ:(\w+):([^\]]*)\]", l):
                if st in ("ALL_SOLID", "SOLID", "SOLID_POWDER") and a not in out:
                    out.append(a)
    return out


MAT_MISSING = []
for k, v in MAT_FIXED.items():
    T("bmat")[k] = v
for a in inorganic_adjs():
    if a in NATIVE:
        T("bmat")[a] = NATIVE[a]
    elif a in EXIST_M and EXIST_M[a][0] == "g":
        T("bmat")[a] = EXIST_M[a][2]
    elif a in EXIST_N:
        T("bmat")[a] = "из " + EXIST_N[a][4].split("|")[1]
    else:
        MAT_MISSING.append(a)

# horn and tail pieces
COUNT = {"a": 1, "two": 2, "three": 3, "four": 4}
HORN_ADJ = [  # english, singular masculine, genitive plural
    ("long, spiral", "длинный спиральный", "длинных спиральных"),
    (" long, curving", "длинный изогнутый", "длинных изогнутых"),  # the Lua has a stray leading space here
    ("short", "короткий", "коротких"),
    ("stubby", "короткий толстый", "коротких толстых"),
    ("broad", "широкий", "широких"),
    ("long, straight", "длинный прямой", "длинных прямых"),
]
TAIL_ADJ = [
    ("long, hanging", "длинный свисающий", "длинных свисающих"),
    ("long, straight", "длинный прямой", "длинных прямых"),
    ("long, curly", "длинный завитой", "длинных завитых"),
    ("short", "короткий", "коротких"),
    ("stubby", "куцый", "куцых"),
    ("narrow", "узкий", "узких"),
]
RU_COUNT = {"two": "два", "three": "три", "four": "четыре"}
HAS = {  # after "It has " (has_desc_func of tweaks); Russian after "У него "
    "wings": "крылья", "feathered wings": "оперённые крылья", "thin wings of stretched skin": "тонкие крылья из натянутой кожи",
    "lacy wings": "ажурные крылья", "a proboscis": "хоботок", "large mandibles": "большие жвалы",
    "a long, swinging trunk": "длинный раскачивающийся хобот", "a short trunk": "короткий хобот",
    "a fat, bulging trunk": "толстый вздутый хобот", "a twisting, jointed trunk": "извивающийся членистый хобот",
    "a curling trunk": "завитой хобот", "a knobby trunk": "узловатый хобот",
    "a round shell": "круглый панцирь", "a spiral shell": "спиральный панцирь", "a square shell": "квадратный панцирь",
    "a knobby shell": "бугристый панцирь", "an enormous shell": "громадный панцирь", "a broad shell": "широкий панцирь",
    "a pair of long antennae": "пара длинных усиков", "a pair of fan-like antennae": "пара веерообразных усиков",
    "a pair of spindly antennae": "пара тонких усиков", "a pair of squat antennae": "пара коротких толстых усиков",
    "a pair of branching antennae": "пара ветвистых усиков", "a pair of knobby antennae": "пара узловатых усиков",
}
for cw, n in COUNT.items():
    for en, sg, gp in TAIL_ADJ:
        if cw == "four":
            continue
        if cw == "a":
            HAS[f"a {en} tail"] = f"{sg} хвост"
        else:
            HAS[f"{cw} {en} tails"] = f"{RU_COUNT[cw]} {gp} хвоста"
    for en, sg, gp in HORN_ADJ:
        if cw == "a":
            HAS[f"a {en} horn"] = f"{sg} рог"
        else:
            HAS[f"{cw} {en} horns"] = f"{RU_COUNT[cw]} {gp} рога"
# the stray space makes "a  long, curving horn" (two spaces) in the game text: keep that spelling only
HAS = {k: v for k, v in HAS.items()}

# "it ..." sentence parts: ru has no subject (works after ", и " and as a sentence of its own)
ADD = {
    # default_desc_adds
    "it has a regal bearing": "у него величавая осанка", "it has an austere look about it": "у него строгий вид",
    "it moves deliberately": "движется размеренно", "it moves about carelessly": "движется беспечно",
    # good_desc_adds
    "it bears a look of unbelievable peace": "на нём печать невероятного покоя",
    "it emanates an aura of giving and kindness": "от него исходит аура щедрости и доброты",
    "joy marks its every movement": "радость отмечает каждое его движение",
    "it moves its will in accordance with the truth of things": "его воля движется в согласии с истиной вещей",
    # evil_desc_adds
    "it is ravening": "оно жаждет добычи", "it is slavering": "из пасти течёт слюна", "it belches and croaks": "рыгает и хрипит",
    "it undulates rhythmically": "ритмично колышется", "it squirms and fidgets": "извивается и ёрзает",
    "it has a bloated body": "у него раздутое тело", "it has a gaunt appearance": "у него измождённый вид",
    "it appears to be emaciated": "вид у него истощённый", "it chants ceaselessly": "безостановочно нараспев бормочет",
    "it murmurs horrible curses": "бормочет жуткие проклятия", "it spouts gibberish periodically": "время от времени несёт тарабарщину",
    "it knows and intones the names of all it encounters": "знает имена всех, кого встречает, и нараспев произносит их",
    "it repeatedly makes threats of torture and death": "раз за разом грозит пытками и смертью",
    # night creatures
    "it mutters to itself as it moves aimlessly": "бесцельно бродит, бормоча себе под нос",
    "it groans from time to time": "время от времени стонет", "it howls into high winds": "воет навстречу сильным ветрам",
    "it shambles sluggishly": "вяло волочит ноги", "it stamps the ground and snorts": "топает по земле и фыркает",
    "it lumbers along steadily from place to place": "размеренно бредёт с места на место",
    "its joints are backward": "суставы у него вывернуты назад", "it moves with uneven jerking motions": "движется неровными рывками",
    "its limbs jut out at asymmetric angles": "его конечности торчат под несимметричными углами",
    "it lopes quickly along the ground": "быстро скачет по земле", "it strides in silence with purpose": "целеустремлённо шагает в тишине",
    "it hurls vicious insults constantly": "непрестанно сыплет злобными оскорблениями",
    "with singular purpose it seeks to destroy the living": "единственная его цель - уничтожить всё живое",
    "it is crazed for blood and flesh": "его мучит безумная жажда крови и плоти", "it is a divine being": "оно - божественное существо",
}
SPHERE_RU = {
    "agriculture": "земледелие", "animals": "животные", "art": "искусство", "balance": "равновесие", "beauty": "красота",
    "birth": "рождение", "blight": "порча", "boundaries": "границы", "caverns": "подземные пещеры", "chaos": "хаос",
    "charity": "благотворительность", "children": "дети", "coasts": "побережья", "consolation": "утешение",
    "courage": "отвага", "crafts": "ремёсла", "creation": "созидание", "dance": "танец", "darkness": "тьма",
    "dawn": "рассвет", "day": "день", "death": "смерть", "deformity": "уродство", "depravity": "порок",
    "discipline": "дисциплина", "disease": "болезни", "dreams": "сны", "dusk": "закат", "duty": "долг", "earth": "земля",
    "family": "семья", "fame": "слава", "fate": "судьба", "fertility": "плодородие", "festivals": "празднества",
    "fire": "огонь", "fish": "рыбы", "fishing": "рыболовство", "food": "еда", "forgiveness": "прощение",
    "fortresses": "крепости", "freedom": "свобода", "gambling": "азартные игры", "games": "игры", "generosity": "щедрость",
    "happiness": "счастье", "healing": "исцеление", "hospitality": "гостеприимство", "hunting": "охота",
    "inspiration": "вдохновение", "jealousy": "ревность", "jewels": "самоцветы", "justice": "правосудие", "labor": "труд",
    "lakes": "озёра", "laws": "законы", "lies": "ложь", "light": "свет", "lightning": "молнии", "longevity": "долголетие",
    "love": "любовь", "loyalty": "верность", "luck": "удача", "lust": "похоть", "marriage": "брак", "mercy": "милость",
    "metals": "металлы", "minerals": "минералы", "misery": "горе", "mist": "туман", "moon": "луна", "mountains": "горы",
    "muck": "грязь", "murder": "убийство", "music": "музыка", "nature": "природа", "night": "ночь", "nightmares": "кошмары",
    "oaths": "клятвы", "oceans": "океаны", "order": "порядок", "painting": "живопись", "peace": "мир",
    "persuasion": "убеждение", "plants": "растения", "poetry": "поэзия", "pregnancy": "беременность", "rain": "дождь",
    "rainbows": "радуги", "rebirth": "возрождение", "revelry": "разгул", "revenge": "месть", "rivers": "реки",
    "rulership": "власть", "rumors": "слухи", "sacrifice": "жертвоприношение", "salt": "соль", "scholarship": "учёность",
    "seasons": "времена года", "silence": "тишина", "sky": "небо", "song": "песня", "speech": "речь", "stars": "звёзды",
    "storms": "бури", "strength": "сила", "suicide": "самоубийство", "sun": "солнце", "theft": "воровство",
    "thralldom": "порабощение", "thunder": "гром", "torture": "пытки", "trade": "торговля", "travelers": "путники",
    "treachery": "предательство", "trees": "деревья", "trickery": "обман", "truth": "истина", "twilight": "сумерки",
    "valor": "доблесть", "victory": "победа", "volcanos": "вулканы", "war": "война", "water": "вода", "wealth": "богатство",
    "weather": "погода", "wind": "ветер", "wisdom": "мудрость", "writing": "письменность", "youth": "юность",
}

# sphere_flavor (creatures.lua) for angels and the like: Russian keyed by sphere token, English read from the Lua.
# "оно" is the neutral subject for "it": no gender is known for the creature.
SPHERE_FLAVOR_RU = {
    "AGRICULTURE": "постоянно высматривает в небе дождь",
    "ANIMALS": "рычит, жужжит, щёлкает и вообще производит разнообразный шум",
    "ART": "оно украшено затейливыми узорами", "BALANCE": "оно безупречно симметрично",
    "BEAUTY": "оно поразительно красиво", "BIRTH": "оно покрыто тонкой плёнкой, как плодный пузырь",
    "BLIGHT": "растения поблизости словно съёживаются, уходя от него",
    "BOUNDARIES": "части его тела тщательно разделены отметками",
    "CAVERNS": "его стоны, кажется, отдаются эхом, где бы оно ни находилось",
    "CHAOS": "оно неистово вертится, бросается из стороны в сторону и воет", "CHARITY": "оно кажется очень приятным",
    "CHILDREN": "оно не упускает случая попрыгать по лужам", "COASTS": "оно словно покрыто скалистыми утёсами",
    "CONSOLATION": "оно излучает печальную доброту", "COURAGE": "оно внушает храбрость всем вокруг",
    "CRAFTS": "оно выглядит рукотворным", "CREATION": "рядом с ним словно из ничего возникают мелкие предметы",
    "DANCE": "при каждом движении оно кружится, скачет и подпрыгивает",
    "DARKNESS": "его трудно разглядеть даже при ярком свете",
    "DAWN": "оно всегда поворачивается навстречу восходящему солнцу",
    "DAY": "оно приятно гудит, когда солнце высоко в небе", "DEATH": "оно хрипло выдыхает",
    "DEFORMITY": "его тело согнуто и уродливо", "DEPRAVITY": "оно неудержимо исходит слюной",
    "DISCIPLINE": "оно движется с большой сосредоточенностью", "DISEASE": "оно покрыто зловонными гнойниками",
    "DREAMS": "подробности его облика легко забываются без усилия",
    "DUSK": "оно никогда не смотрит в сторону солнца",
    "DUTY": "оно совершенно неподвижно, когда не совершает намеренных действий",
    "EARTH": "оно выглядит очень прочным и коренастым",
    "FAMILY": "оно, кажется, в близком родстве со всеми остальными своего рода",
    "FAME": "куда бы оно ни шло, за ним следуют фанфары",
    "FATE": "оно, кажется, никогда не тревожится и не удивляется ничему происходящему",
    "FERTILITY": "оно выглядит очень здоровым", "FESTIVALS": "на ходу оно скачет и кружится",
    "FIRE": "вокруг него постоянно поднимается вверх сияние",
    "FISH": "оно чувствует себя уютно, только когда находится в воде",
    "FISHING": "оно всегда осторожно ходит вокруг воды", "FOOD": "оно пахнет восхитительной свежей выпечкой",
    "FORGIVENESS": "рядом с ним невозможно держать обиду", "FORTRESSES": "оно выглядит очень прочным",
    "FREEDOM": "оно охотно перебирается с места на место", "GAMBLING": "оно время от времени меняет один цвет на другой",
    "GAMES": "оно хихикает без причины", "GENEROSITY": "рядом с ним хочется отдать всё своё имущество",
    "HAPPINESS": "оно, кажется, постоянно улыбается", "HEALING": "его окружает мягкая атмосфера",
    "HOSPITALITY": "оно излучает ауру радушия", "HUNTING": "двигаясь, оно пристально осматривает землю",
    "INSPIRATION": "по его поверхности время от времени пробегают вспышки энергии",
    "JEALOUSY": "оно кажется очень озлобленным существом",
    "JEWELS": "всё его тело словно огранено симметричными гранями", "JUSTICE": "оно, кажется, готово судить других",
    "LABOR": "оно действует очень обдуманно", "LAKES": "оно двигается тяжело и неспешно",
    "LAWS": "вид у него очень суровый", "LIES": "если не вглядываться, оно кажется безупречно честным",
    "LIGHT": "оно возвращает окружающий свет с новой яркостью и силой", "LIGHTNING": "оно потрескивает от энергии",
    "LONGEVITY": "оно всегда смотрит куда-то вдаль", "LOVE": "оно с тоской смотрит на тех, кто рядом",
    "LOYALTY": "оно никогда не бросает своих спутников", "LUCK": "оно время от времени внезапно меняет направление",
    "LUST": "у него тревожный, пристальный взгляд", "MARRIAGE": "оно насмехается над встречными, не состоящими в браке",
    "MERCY": "оно всегда выглядит так, словно вот-вот заплачет",
    "METALS": "на многих частях его тела острые мерцающие края", "MINERALS": "у него угловатый облик",
    "MISERY": "оно издаёт удручающий стон", "MIST": "его трудно разглядеть",
    "MOON": "оно меняет цвет вместе с фазами луны", "MOUNTAINS": "оно очень крепко сложено",
    "MUCK": "от него исходит мерзкое зловоние", "MURDER": "оно не выносит ничего живого",
    "MUSIC": "оно издаёт чистые звуки, двигаясь в такт", "NATURE": "оно чувствует себя лучше всего на открытом воздухе",
    "NIGHT": "оно жутко отражает свет звёзд и луны",
    "NIGHTMARES": "оно напоминает смотрящим на него о самых неприятных воспоминаниях",
    "OATHS": "оно не может прямо смотреть на того, кто нарушил клятву",
    "OCEANS": "оно всегда поднимает часть тела к луне", "ORDER": "оно двигается очень скованно",
    "PAINTING": "его поверхность всегда оживлена освежающей игрой цвета", "PEACE": "оно держится невероятно спокойно",
    "PERSUASION": "оно раскачивается взад-вперёд, когда в его присутствии кто-нибудь меняет мнение",
    "PLANTS": "когда солнце в небе, оно всегда указывает в его сторону",
    "POETRY": "оно время от времени читает стихи на странном языке",
    "PREGNANCY": "оно выглядит так, словно ждёт потомства", "RAIN": "оно оставляет воду везде, где проходит",
    "RAINBOWS": "оно поразительно красочно",
    "REBIRTH": "ежемгновенно оно переходит от вялости к предельной живости и обратно",
    "REVELRY": "оно двигается подпрыгивающим ритмом",
    "REVENGE": "при общении оно не отводит неподвижный немигающий взгляд",
    "RIVERS": "его внешняя поверхность, кажется, течёт вокруг тела", "RULERSHIP": "ему трудно не повиноваться",
    "RUMORS": "оно всегда охотно кивает, когда кто-нибудь говорит",
    "SACRIFICE": "оно побуждает окружающих на великие жертвы",
    "SALT": "оно делает воду поблизости непригодной для питья",
    "SCHOLARSHIP": "оно всегда погружено в глубокие размышления", "SEASONS": "его облик вечно меняется",
    "SILENCE": "оно не издаёт ни звука", "SKY": "по его поверхности медленно перемещается узор",
    "SONG": "оно бесконечно поёт прекрасные песни", "SPEECH": "оно внимательно слушает всякого, кто говорит",
    "STARS": "после наступления ночи оно, кажется, искрится", "STORMS": "его движение - звук ветра и дождя",
    "STRENGTH": "оно крепко сложено", "SUICIDE": "оно бормочет себе под нос о смерти",
    "SUN": "на него трудно смотреть прямо",
    "THEFT": "его внимание всегда приковано к самому ценному предмету поблизости",
    "THRALLDOM": "его движения звучат как лязг цепей", "THUNDER": "оно невероятно шумно",
    "TORTURE": "оно словно покрыто острыми крюками и шипами",
    "TRADE": "оно больше всего довольно, когда дует попутный ветер",
    "TRAVELERS": "оно никогда не останавливается совсем", "TREACHERY": "рядом с ним неуютно",
    "TREES": "оно сверху тяжелее, чем снизу", "TRICKERY": "оно время от времени тихо посмеивается про себя",
    "TRUTH": "всё его тело напрягается, когда в его присутствии кто-нибудь лжёт",
    "TWILIGHT": "оно коротко стрекочет перед рассветом и сразу после наступления ночи",
    "VALOR": "оно всегда пытается ободрить любого сражающегося рядом призывами к отваге, даже врагов",
    "VICTORY": "оно, кажется, очень собой гордится", "VOLCANOS": "оно, кажется, ярко светится изнутри",
    "WAR": "оно ревёт и кричит без передышки", "WATER": "двигаясь, оно словно течёт",
    "WEALTH": "оно, кажется, всегда что-то считает",
    "WEATHER": "его облик меняется в зависимости от облаков и осадков над ним",
    "WIND": "его постоянно окружает порыв ветра", "WISDOM": "оно действует с непоколебимым спокойствием",
    "WRITING": "оно покрыто божественными письменами", "YOUTH": "оно бодро и энергично на вид",
}


def sphere_flavor_en():
    t = open(LUA + "creatures.lua", encoding="utf-8", errors="replace").read()
    m = re.search(r"sphere_flavor=\{(.*?)\n\}", t, re.S)
    return re.findall(r'(\w+)=\{add="([^"]+)"', m.group(1))


# ---------------------------------------------------------------- colors (world.descriptor.color names)
# adjective lemma -> "<gen> цвета" / "<ins> цветом"; "=noun" -> "цвета <noun>" / "цветом <noun>"
COLORS = {
    "amber": "янтарный", "amethyst": "аметистовый", "aqua": "светло-бирюзовый", "aquamarine": "аквамариновый",
    "ash gray": "пепельно-серый", "auburn": "каштаново-рыжий", "azure": "лазурный", "beige": "бежевый", "black": "чёрный",
    "blue": "синий", "brass": "латунный", "bronze": "бронзовый", "brown": "коричневый", "buff": "палевый",
    "burnt sienna": "терракотовый", "burnt umber": "=жжёной умбры", "cardinal": "ярко-красный", "carmine": "карминовый",
    "cerulean": "лазурно-голубой", "charcoal": "угольный", "chartreuse": "шартрезовый", "chestnut": "каштановый",
    "chocolate": "шоколадный", "cinnamon": "коричный", "clear": "прозрачный", "cobalt": "кобальтовый", "copper": "медный",
    "cream": "кремовый", "crimson": "багровый", "dark blue": "тёмно-синий", "dark brown": "тёмно-коричневый",
    "dark chestnut": "тёмно-каштановый", "dark green": "тёмно-зелёный", "dark indigo": "тёмно-индиговый",
    "dark olive": "тёмно-оливковый", "dark peach": "тёмно-персиковый", "dark pink": "тёмно-розовый",
    "dark scarlet": "тёмно-алый", "dark tan": "тёмно-песочный", "dark violet": "тёмно-фиолетовый", "ecru": "светло-бежевый",
    "eggplant": "баклажановый", "emerald": "изумрудный", "fern green": "папоротниково-зелёный", "flax": "льняной",
    "fuchsia": "фуксиевый", "gold": "золотой", "golden yellow": "золотисто-жёлтый", "goldenrod": "золотарниковый",
    "gray": "серый", "green": "зелёный", "green-yellow": "зеленовато-жёлтый", "heliotrope": "гелиотроповый",
    "indigo": "индиговый", "ivory": "=слоновой кости", "jade": "нефритовый", "lavender": "лавандовый",
    "lavender blush": "бледно-лавандовый", "lemon": "лимонный", "light blue": "голубой", "light brown": "светло-коричневый",
    "lilac": "сиреневый", "lime": "лаймовый", "mahogany": "махагоновый", "maroon": "бордовый", "mauve": "розовато-лиловый",
    "mauve taupe": "серо-лиловый", "midnight blue": "полуночно-синий", "mint green": "мятно-зелёный",
    "moss green": "мшисто-зелёный", "ochre": "охристый", "olive": "оливковый", "orange": "оранжевый",
    "pale blue": "бледно-голубой", "pale brown": "бледно-коричневый", "pale chestnut": "бледно-каштановый",
    "pale pink": "бледно-розовый", "peach": "персиковый", "pearl": "жемчужный", "periwinkle": "барвинковый",
    "pine green": "сосново-зелёный", "pink": "розовый", "plum": "сливовый", "puce": "буро-фиолетовый", "pumpkin": "тыквенный",
    "purple": "пурпурный", "raw umber": "=сырой умбры", "red": "красный", "red-purple": "красно-пурпурный", "rose": "=розы",
    "russet": "рыжевато-коричневый", "rust": "ржавый", "saffron": "шафрановый", "scarlet": "алый",
    "sea green": "=морской волны", "sepia": "сепиевый", "silver": "серебряный", "sky blue": "небесно-голубой",
    "slate gray": "сланцево-серый", "spring green": "салатовый", "tan": "=загара", "dark taupe": "тёмно-серо-коричневый",
    "taupe gray": "серо-бурый", "taupe": "серо-коричневый", "purple taupe": "лилово-коричневый",
    "pale taupe": "бледно-серо-коричневый", "rose taupe": "розово-коричневый", "sandy taupe": "песочно-коричневый",
    "teal": "сине-зелёный", "turquoise": "бирюзовый", "vermilion": "киноварный", "violet": "фиолетовый", "white": "белый",
    "yellow": "жёлтый", "yellow-green": "жёлто-зелёный", "blue-gray": "голубовато-серый", "apple green": "яблочно-зелёный",
    "bright green": "ярко-зелёный", "leaf green": "листвяно-зелёный", "zesty green": "пряно-зелёный",
    "woodland green": "=лесной зелени", "grass green": "травяной", "vibrant green": "насыщенно-зелёный",
    "eucalyptus": "эвкалиптовый", "sea foam": "=морской пены", "glacier blue": "ледниково-голубой",
    "river blue": "=речной синевы", "cornflower": "васильковый", "deep sea blue": "глубоководно-синий",
    "dark azure": "тёмно-лазурный", "ultramarine": "ультрамариновый", "sapphire": "сапфировый",
    "crocus purple": "крокусово-пурпурный", "foxglove": "=наперстянки", "orchid pink": "орхидейно-розовый",
    "raspberry pink": "малиново-розовый",
}


def adj_case(lemma, case):
    last = lemma[:-2][-1]
    end = lemma[-2:]
    if case == "gen":
        return lemma[:-2] + ("его" if end == "ий" and last not in "кгх" else "ого")
    return lemma[:-2] + ("им" if end == "ий" else "ым")  # ins


def color_phrase(c, case):
    if c.startswith("="):
        return ("цвета " if case == "gen" else "цветом ") + c[1:]
    return adj_case(c, case) + (" цвета" if case == "gen" else " цветом")


for en, c in COLORS.items():
    T("bcolor")[en] = color_phrase(c, "gen")
    T("bcolori")[en] = color_phrase(c, "ins")

# surface texture predicates (color_desc): hair/skin are feminine, feathers plural, scales get two predicates
HAIR = {"long and shaggy": "длинная и лохматая", "very curly": "очень курчавая", "short and even": "короткая и ровная",
        "patchy": "клочковатая", "unkempt": "неухоженная", "long and straight": "длинная и прямая", "long and wavy": "длинная и волнистая"}
FEATHERS = {"fluffed-out": "распушённые", "downy": "пуховые", "long and broad": "длинные и широкие",
            "long and sparse": "длинные и редкие", "patchy": "клочковатые", "long and narrow": "длинные и узкие"}
SCALES1 = {"small": "мелкие", "large": "крупные", "round": "круглые", "blocky": "угловатые", "jagged": "зазубренные",
           "oval-shaped": "овальные"}
SCALES2 = {"overlapping": "налегающие друг на друга", "set far apart": "расставленные далеко друг от друга",
           "close-set": "плотно посаженные"}
SKIN = {"waxy": "восковая", "leathery": "кожистая", "warty": "бородавчатая", "sleek and smooth": "лоснящаяся и гладкая",
        "rough and cracked": "грубая и потрескавшаяся", "wrinkled": "морщинистая"}
EXO = {"waxy": "восковой", "leathery": "кожистый", "warty": "бородавчатый", "sleek and smooth": "лоснящийся и гладкий",
       "rough and cracked": "грубый и потрескавшийся", "wrinkled": "морщинистый"}
for name, d in (("bhair", HAIR), ("bfeath", FEATHERS), ("bscale1", SCALES1), ("bscale2", SCALES2), ("bskin", SKIN), ("bexo", EXO)):
    T(name).update(d)

for k, v in HAS.items():
    T("bhas")[k] = v
    T("bhas2")[k] = v  # same piece after "It has "


def cap(s):
    return s[:1].upper() + s[1:]


ADD_EN = dict(ADD)
for tok, en in sphere_flavor_en():
    ru = SPHERE_FLAVOR_RU[tok]
    ADD_EN[en] = ru
for en, ru in ADD_EN.items():
    # after "У него крылья, и " a bare verb needs its subject: "и оно извивается и ёрзает"
    own = ru.startswith(("у него", "на нём", "от него", "его ", "оно ", "из пасти", "суставы", "радость"))
    T("badd")[en] = ru if own else "оно " + ru
    T("baddcap")[cap(en)] = cap(ru)
for tok, en in sphere_flavor_en():
    assert tok in SPHERE_FLAVOR_RU, tok
for k, v in SPHERE_RU.items():
    T("bsphere")[k] = v

BEWARE = {
    "poisonous sting": "ядовитого жала", "fire": "его огня", "webs": "его паутины", "poisonous vapors": "его ядовитых паров",
    "poisonous gas": "его ядовитого газа", "deadly dust": "его смертоносной пыли", "deadly spittle": "его смертоносной слюны",
    "noxious secretions": "его зловредных выделений", "deadly blood": "его смертоносной крови",
    "poisonous bite": "его ядовитого укуса", "hunger for warm blood": "его жажды тёплой крови",
}
BEWARE_RU = {  # "Beware its X!" -> whole sentence (genitive after "Берегитесь")
    "poisonous sting": "Берегитесь его ядовитого жала!", "fire": "Берегитесь его огня!", "webs": "Берегитесь его паутины!",
    "poisonous vapors": "Берегитесь его ядовитых паров!", "poisonous gas": "Берегитесь его ядовитого газа!",
    "deadly dust": "Берегитесь его смертоносной пыли!", "deadly spittle": "Берегитесь его смертоносной слюны!",
    "noxious secretions": "Берегитесь его зловредных выделений!", "deadly blood": "Берегитесь его смертоносной крови!",
    "poisonous bite": "Берегитесь его ядовитого укуса!", "hunger for warm blood": "Берегитесь его жажды тёплой крови!",
}

# ---------------------------------------------------------------- patterns
P = ["# generated by work/gen_beasts.py: do not edit by hand",
     "# procedural creature descriptions (forgotten beasts, titans, demons, night creatures, experiments, angels); tables in data/m1/sb_beasts.tsv"]


def pat(en, ru):
    P.append(f"{en}\t{ru}")


# 1. what the exe says before the description (legends page)
for art in ("a", "an"):
    pat(f"{{1:any}} was {art} {{2:np}}.", "{1} - {2:nom}.")
pat("{1:any} was associated with {2:@bsphere+}.", "С {1} связаны сферы: {2}.")

# 2. first sentence: A <size> <tweak adjectives> <animal> [form] [with] [composed of]
FORMS = [("", ""), (" in humanoid form", ", в человекоподобной форме"),
         (" twisted into humanoid form", ", {1?скрученный|скрученная|скрученное|скрученные} в человекоподобную форму")]
WITHS = [("", ""), (" with lidless eyes", ", с глазами без век"), (" with external ribs", ", с рёбрами снаружи")]
MATS = [("", ""), (" composed of {4:@bmat}", ", {4}")]
for art in ("A", "An"):
    for fe, fr in FORMS:
        for we, wr in WITHS:
            for me, mr in MATS:
                ru = "{1:nom,cap}" + fr + wr + mr
                if not fr and not wr and mr:
                    ru = "{1:nom,cap} {4}"  # Огромный волк из твёрдой соли.
                pat(f"{art} {{1:np}}{fe}{we}{me}.", ru + ".")

# 3. "It has X." / "It has X and it has Y." / a sentence of its own
pat("It has {1:@bhas}.", "У него {1}.")
pat("It has {1:@bhas} and {2:@badd}.", "У него {1}, и {2}.")
pat("{1:@baddcap}.", "{1}.")

# 4. eyes and surface (color_desc)
pat("Its eyes glow {1:@bcolori}.", "Его глаза светятся {1}.")
pat("Its eye glows {1:@bcolori}.", "Его глаз светится {1}.")
pat("Its {1:@bcolor} hair is {2:@bhair}.", "Его шерсть {1}, {2}.")
pat("Its {1:@bcolor} feathers are {2:@bfeath}.", "Его перья {1}, {2}.")
pat("Its {1:@bcolor} scales are {2:@bscale1} and {3:@bscale2}.", "Его чешуя {1}, чешуйки {2} и {3}.")
pat("Its {1:@bcolor} skin is {2:@bskin}.", "Его кожа {1}, {2}.")
pat("Its {1:@bcolor} exoskeleton is {2:@bexo}.", "Его панцирь {1}, {2}.")

# 5. attacks and end phrases
for en, ru in BEWARE_RU.items():
    pat(f"Beware its {en}!", ru)
pat("Now you will know why you fear the night.", "Теперь вы узнаете, почему страшитесь ночи.")


def write(path, lines):
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def write_all():
    write("data/lex/l027_beasts.tsv", build_lexicon())
    rows = ["# generated by work/gen_beasts.py: do not edit by hand", "# tables for data/patterns_beasts.tsv"]
    for name, d in TABLES.items():
        for en, ru in d.items():
            rows.append(f"@{name}:{en}\t{ru}")
    write("data/m1/sb_beasts.tsv", rows)
    write("data/patterns_beasts.tsv", P)
    print("lexicon", len(build_lexicon()) - 2, "table rows", len(rows) - 2, "patterns", len(P) - 2)
    print("materials without Russian:", MAT_MISSING)


# ---------------------------------------------------------------- sampler: composes sentences the way build_description does
def animals():
    t = open(LUA + "creatures/rcp.lua", encoding="utf-8", errors="replace").read()
    return list(dict.fromkeys(re.findall(r'name_string="([^"]+)"', t)))


SIZES = ["", " great", " gigantic", " towering", "n enormous", " huge", " very large", " large", " very small", " small"]
# tweak -> (adj, form, with, has-function)
def _tails():
    c = random.choice(["a", "two", "three"])
    adj = random.choice(TAIL_ADJ)[0]
    return f"{c} {adj} tail" if c == "a" else f"{c} {adj} tails"


def _horns():
    c = random.choice(["a", "two", "three", "four"])
    adj = random.choice(HORN_ADJ)[0]
    return (f"a {adj} horn" if c == "a" else f"{c} {adj} horns")


TWEAKS = {
    "WINGS": (None, None, None, lambda: random.choice(["wings", "feathered wings", "thin wings of stretched skin", "lacy wings"])),
    "TAIL": (None, None, None, _tails), "PROBOSCIS": (None, None, None, lambda: "a proboscis"),
    "TRUNK": (None, None, None, lambda: random.choice([k for k in HAS if "trunk" in k])),
    "SHELL": (None, None, None, lambda: random.choice([k for k in HAS if "shell" in k])),
    "ANTENNAE": (None, None, None, lambda: random.choice([k for k in HAS if "antennae" in k])),
    "HEAD_HORNS": (None, None, None, _horns), "LARGE_MANDIBLES": (None, None, None, lambda: "large mandibles"),
    "NO_EYES": ("eyeless", None, None, None), "ONE_EYE": ("one-eyed", None, None, None),
    "THREE_EYES": ("three-eyed", None, None, None), "BEAK_MISSING": ("beakless", None, None, None),
    "NOSE_MISSING": ("noseless", None, None, None), "LIDLESS_EYES": (None, None, "with lidless eyes", None),
    "SKINLESS": ("skinless", None, None, None), "HAIR": ("hairy", None, None, None), "FEATHERS": ("feathered", None, None, None),
    "SCALES": ("scaly", None, None, None), "SKIN_BONES": ("fleshy", None, None, None), "SKIN": ("fleshy", None, None, None),
    "EXOSKELETON": ("armored", None, None, None), "SIX_LEGGED": ("six-legged", None, None, None),
    "EIGHT_LEGGED": ("eight-legged", None, None, None), "MAKE_HUMANOID": (None, "in humanoid form", None, None),
    "RIBS_EXTERNAL": (None, None, "with external ribs", None),
}
SURF = {"HAIR": ("hair", HAIR), "FEATHERS": ("feathers", FEATHERS), "SCALES": ("scales", None), "SKIN_BONES": ("skin", SKIN),
        "SKIN": ("skin", SKIN), "EXOSKELETON": ("exoskeleton", EXO)}


def sample_beast():
    """One creature description as a list of sentences."""
    size = random.choice(SIZES)
    names = list(TWEAKS)
    btc = random.choice(names + [None] * 6)
    btc2 = random.choice(names + [None] * 6)
    adj = [TWEAKS[x][0] for x in (btc2, btc) if x and TWEAKS[x][0]]
    desc = "A" + size + " " + "".join(a + " " for a in adj) + random.choice(animals())
    if btc and TWEAKS[btc][1]:
        desc += " " + ("twisted into humanoid form" if random.random() < 0.3 else TWEAKS[btc][1])
    if btc2 and TWEAKS[btc2][2]:
        desc += " " + TWEAKS[btc2][2]
    if random.random() < 0.6:
        desc += " composed of " + random.choice(list(T("bmat")))
    out = [desc + "."]
    has = TWEAKS[btc][3]() if btc and TWEAKS[btc][3] else None
    pool = [k for k in T("badd") if k not in SPHERE_FLAVOR_EN_SET] if random.random() < 0.85 else list(T("badd"))
    add = random.choice(pool) if random.random() < 0.9 else None
    if has and add:
        out.append(f"It has {has} and {add}.")
    elif has:
        out.append(f"It has {has}.")
    elif add:
        out.append(cap(add) + ".")
    if random.random() < 0.3:
        c = random.choice(list(COLORS))
        out.append(f"Its eyes glow {c}." if random.random() < 0.7 else f"Its eye glows {c}.")
    for sf in (btc, btc2):
        if sf in SURF and random.random() < 0.8:
            nm, tab = SURF[sf]
            c = random.choice(list(COLORS))
            if nm == "scales":
                out.append(f"Its {c} scales are {random.choice(list(SCALES1))} and {random.choice(list(SCALES2))}.")
            else:
                out.append(f"Its {c} {nm} {'are' if nm == 'feathers' else 'is'} {random.choice(list(tab))}.")
            break
    if random.random() < 0.7:
        out.append("Beware its " + random.choice(list(BEWARE_RU)) + "!")
    return out


SPHERE_FLAVOR_EN_SET = {en for _, en in sphere_flavor_en()}
REAL = [
    "Tharumi Werefiend the Evil Witch of Flies was a forgotten beast.",
    "It was the only one of its kind.",
    "A great wolf composed of solid salt.",
    "A great wolf composed of solid salt.",
    "It has large mandibles and it has a bloated body.",
    "Beware its poisonous gas!",
    "Tharumi was associated with caverns and murder.",
    "An enormous three-eyed buffalo.",
    "It has three long, spiral horns and it undulates rhythmically.",
    "Its foxglove hair is very curly.",
    "Beware its webs!",
    "Meli was associated with caverns, chaos and water.",
    "Meli was a forgotten beast.",
    "Cloutfathers the Greatest War was a bronze colossus.",
    "Cloutfathers was associated with war, strength and metals.",
]


def write_sample(n=300):
    random.seed(53)
    lines = list(REAL)
    while len(lines) < n + len(REAL):
        lines += sample_beast()
    for sp in random.sample(list(SPHERE_RU), 12):
        lines.append(f"Zirugdul was associated with {sp}.")
    a, b, c = random.sample(list(SPHERE_RU), 3)
    lines.append(f"Mebzuth was associated with {a}, {b} and {c}.")
    write("work/beast_sents.txt", lines)
    print("sample sentences", len(lines))


if __name__ == "__main__":
    write_all()
    write_sample()
