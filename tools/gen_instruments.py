"""Generated musical instruments: the exe makes them up at world creation (a made-up name such as "oddom", its
pieces and a description glued from pieces, numbers, materials and timbre words). This writes patterns for every
sentence shape of that grammar (exe strings around 24452416..24464800 in work/exe_runs_off.txt) with tables for the
variable words. The instrument name is the `coined` slot: transliterated and declined.
Usage: python tools/gen_instruments.py -> data/patterns_instruments.tsv, data/m1/s048_instruments.tsv"""
import itertools

I = "{1:coined}"
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_word(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    return ONES[n // 100] + " hundred" + (" " + num_word(n % 100) if n % 100 else "")


# materials: Russian genitive after "из"
MAT = {"wooden": "дерева", "ceramic": "керамики", "metal": "металла", "stone": "камня", "bone": "кости",
       "glass": "стекла", "leather": "кожи", "silk": "шёлка", "shell": "раковины", "cloth": "ткани",
       "plant fiber": "растительного волокна", "thread": "нити"}
SIZE = {"tiny": "крошечный", "small": "небольшой", "mid-size": "средний", "large": "большой", "huge": "огромный"}
HOLD = {"hand-held": "ручной", "stationary": "стационарный"}
PITCH = {"extremely low": "предельно низкого", "very low": "очень низкого", "low": "низкого", "mid-low": "пониженного",
         "middle": "среднего", "mid-high": "повышенного", "high": "высокого", "very high": "очень высокого",
         "extremely high": "предельно высокого"}
TIMBRE = {"breathy": "придыхательный", "breezy": "воздушный", "bright": "яркий", "brittle": "ломкий", "broad": "широкий",
          "buzzy": "жужжащий", "choppy": "отрывистый", "clear": "чистый", "crisp": "хрусткий", "dark": "тёмный",
          "delicate": "нежный", "dull": "глухой", "eerie": "жутковатый", "even": "ровный", "evolving": "изменчивый",
          "flat": "плоский", "floating": "парящий", "fluid": "текучий", "focused": "сосредоточенный", "fragile": "хрупкий",
          "full": "полный", "gentle": "мягкий", "graceful": "изящный", "harsh": "резкий", "heavy": "тяжёлый",
          "light": "лёгкий", "liquid": "журчащий", "mellow": "сочный", "muddy": "мутный", "nasal": "гнусавый",
          "noisy": "шумный", "piercing": "пронзительный", "pure": "чистый", "quavering": "дрожащий", "raspy": "скрипучий",
          "raucous": "хриплый", "reedy": "тростниковый", "resonant": "звучный", "rich": "богатый", "ringing": "звенящий",
          "rippling": "переливчатый", "rough": "грубый", "round": "округлый", "rugged": "шершавый", "sharp": "острый",
          "shrill": "визгливый", "slicing": "режущий", "smooth": "гладкий", "sonorous": "раскатистый",
          "sparkling": "искрящийся", "sparse": "скупой", "steady": "устойчивый", "strained": "напряжённый",
          "strident": "пронзительный", "strong": "сильный", "sweet": "сладкий", "thin": "тонкий", "vibrating": "вибрирующий",
          "warm": "тёплый", "watery": "водянистый", "wavering": "колеблющийся", "wispy": "призрачный", "wobbling": "качающийся"}
REG = {"low": "Нижний", "middle": "Средний", "high": "Верхний", "top": "Высший"}
OCT = {"one": "одну октаву", "two": "две октавы", "three": "три октавы", "four": "четыре октавы", "five": "пять октав",
       "six": "шесть октав", "seven": "семь октав", "eight": "восемь октав", "nine": "девять октав", "ten": "десять октав"}
OCT_HALF = {"one": "полторы октавы", "two": "две с половиной октавы", "three": "три с половиной октавы",
            "four": "четыре с половиной октавы", "five": "пять с половиной октав", "six": "шесть с половиной октав",
            "seven": "семь с половиной октав", "eight": "восемь с половиной октав"}
REGS = {"two": "два регистра", "three": "три регистра", "four": "четыре регистра", "five": "пять регистров"}

# pieces: English singular-or-plural as the game names them, Russian nominative, genitive... and number (s/p)
# (nom, dat, ins, number)
PIECE = {
    "keyboard": ("клавиатура", "клавиатуре", "клавиатурой", "s"), "body": ("корпус", "корпусу", "корпусом", "s"),
    "bellows": ("мехи", "мехам", "мехами", "p"), "case": ("корпус", "корпусу", "корпусом", "s"),
    "console": ("пульт", "пульту", "пультом", "s"), "chest": ("короб", "коробу", "коробом", "s"),
    "bells": ("колокола", "колоколам", "колоколами", "p"), "bell": ("колокол", "колоколу", "колоколом", "s"),
    "pipes": ("трубы", "трубам", "трубами", "p"), "pipe": ("труба", "трубе", "трубой", "s"),
    "pump": ("насос", "насосу", "насосом", "s"), "yoke": ("перекладина", "перекладине", "перекладиной", "s"),
    "sound-chest": ("резонатор", "резонатору", "резонатором", "s"), "strings": ("струны", "струнам", "струнами", "p"),
    "string": ("струна", "струне", "струной", "s"), "frame": ("рама", "раме", "рамой", "s"),
    "plectrum": ("плектр", "плектру", "плектром", "s"), "blowpipe": ("вдувная трубка", "вдувной трубке", "вдувной трубкой", "s"),
    "wind chest": ("воздушная камера", "воздушной камере", "воздушной камерой", "s"), "bag": ("мешок", "мешку", "мешком", "s"),
    "melody pipe": ("мелодическая трубка", "мелодической трубке", "мелодической трубкой", "s"),
    "melody pipes": ("мелодические трубки", "мелодическим трубкам", "мелодическими трубками", "p"),
    "drone pipe": ("бурдонная трубка", "бурдонной трубке", "бурдонной трубкой", "s"),
    "drone pipes": ("бурдонные трубки", "бурдонным трубкам", "бурдонными трубками", "p"),
    "neck": ("гриф", "грифу", "грифом", "s"), "neck bowl": ("резонаторная чаша", "резонаторной чаше", "резонаторной чашей", "s"),
    "bow": ("смычок", "смычку", "смычком", "s"), "hammers": ("молоточки", "молоточкам", "молоточками", "p"),
    "hammer": ("молоточек", "молоточку", "молоточком", "s"), "stand": ("подставка", "подставке", "подставкой", "s"),
    "mallet": ("колотушка", "колотушке", "колотушкой", "s"), "mallets": ("колотушки", "колотушкам", "колотушками", "p"),
    "stick": ("палочка", "палочке", "палочкой", "s"), "sticks": ("палочки", "палочкам", "палочками", "p"),
    "head": ("мембрана", "мембране", "мембраной", "s"), "heads": ("мембраны", "мембранам", "мембранами", "p"),
    "drum": ("барабан", "барабану", "барабаном", "s"), "drums": ("барабаны", "барабанам", "барабанами", "p"),
    "chime": ("колокольчик", "колокольчику", "колокольчиком", "s"), "chimes": ("колокольчики", "колокольчикам", "колокольчиками", "p"),
    "triangle": ("треугольник", "треугольнику", "треугольником", "s"), "triangles": ("треугольники", "треугольникам", "треугольниками", "p"),
    "bowl": ("чаша", "чаше", "чашей", "s"), "bowls": ("чаши", "чашам", "чашами", "p"),
    "ring": ("кольцо", "кольцу", "кольцом", "s"), "rings": ("кольца", "кольцам", "кольцами", "p"),
    "bar": ("брусок", "бруску", "бруском", "s"), "bars": ("бруски", "брускам", "брусками", "p"),
    "block": ("колода", "колоде", "колодой", "s"), "blocks": ("колоды", "колодам", "колодами", "p"),
    "plectra": ("плектры", "плектрам", "плектрами", "p"), "keyboards": ("клавиатуры", "клавиатурам", "клавиатурами", "p"),
    "bodies": ("корпуса", "корпусам", "корпусами", "p"), "cases": ("корпуса", "корпусам", "корпусами", "p"),
    "chests": ("короба", "коробам", "коробами", "p"), "pumps": ("насосы", "насосам", "насосами", "p"),
    "yokes": ("перекладины", "перекладинам", "перекладинами", "p"), "frames": ("рамы", "рамам", "рамами", "p"),
    "sound-chests": ("резонаторы", "резонаторам", "резонаторами", "p"), "necks": ("грифы", "грифам", "грифами", "p"),
    "neck bowls": ("резонаторные чаши", "резонаторным чашам", "резонаторными чашами", "p"),
    "bows": ("смычки", "смычкам", "смычками", "p"), "stands": ("подставки", "подставкам", "подставками", "p"),
    "blowpipes": ("вдувные трубки", "вдувным трубкам", "вдувными трубками", "p"),
    "wind chests": ("воздушные камеры", "воздушным камерам", "воздушными камерами", "p"),
    "bags": ("мешки", "мешкам", "мешками", "p"), "consoles": ("пульты", "пультам", "пультами", "p"),
}
SHAPE = {"hourglass": "в форме песочных часов", "bowl-shaped": "в форме чаши", "stick": "в форме палочки"}

# what a piece does: English (singular verb, plural verb), Russian (singular, plural)
PRED = [
    (("allows the musician to select the pitch of the instrument.", "allow the musician to select the pitch of the instrument."),
     ("позволяет музыканту выбирать высоту тона инструмента.", "позволяют музыканту выбирать высоту тона инструмента.")),
    (("is the housing for the workings of the instrument.", "are the housing for the workings of the instrument."),
     ("служит корпусом для механизма инструмента.", "служат корпусом для механизма инструмента.")),
    (("is used to send air through the instrument.", "are used to send air through the instrument."),
     ("нагнетает воздух в инструмент.", "нагнетают воздух в инструмент.")),
    (("is used to supply air to the instrument.", "are used to supply air to the instrument."),
     ("подаёт воздух в инструмент.", "подают воздух в инструмент.")),
    (("vibrates, producing the sound of the instrument.", "vibrate, producing the sound of the instrument."),
     ("вибрирует, создавая звук инструмента.", "вибрируют, создавая звук инструмента.")),
    (("vibrates, causing the instrument to produce sound.", "vibrate, causing the instrument to produce sound."),
     ("вибрирует, и инструмент звучит.", "вибрируют, и инструмент звучит.")),
    (("of the instrument vibrates with the strings, producing sound.", "of the instrument vibrate with the strings, producing sound."),
     ("вибрирует вместе со струнами, создавая звук.", "вибрируют вместе со струнами, создавая звук.")),
    (("of the instrument vibrates with the string, producing sound.", "of the instrument vibrate with the string, producing sound."),
     ("вибрирует вместе со струной, создавая звук.", "вибрируют вместе со струной, создавая звук.")),
    (("vibrates with the rest of the instrument, producing sound.", "vibrate with the rest of the instrument, producing sound."),
     ("вибрирует вместе со всем инструментом, создавая звук.", "вибрируют вместе со всем инструментом, создавая звук.")),
    (("plucks the strings of the instrument.", "pluck the strings of the instrument."),
     ("защипывает струны инструмента.", "защипывают струны инструмента.")),
    (("plucks the string of the instrument.", "pluck the string of the instrument."),
     ("защипывает струну инструмента.", "защипывают струну инструмента.")),
    (("is drawn across the strings of the instrument.", "are drawn across the strings of the instrument."),
     ("проводится по струнам инструмента.", "проводятся по струнам инструмента.")),
    (("is drawn across the string of the instrument.", "are drawn across the string of the instrument."),
     ("проводится по струне инструмента.", "проводятся по струне инструмента.")),
    (("strikes the strings of the instrument.", "strike the strings of the instrument."),
     ("ударяет по струнам инструмента.", "ударяют по струнам инструмента.")),
    (("strikes the string of the instrument.", "strike the string of the instrument."),
     ("ударяет по струне инструмента.", "ударяют по струне инструмента.")),
    (("allows the musician room to stop strings and select the pitch of the instrument.",
      "allow the musician room to stop strings and select the pitch of the instrument."),
     ("даёт музыканту место, чтобы прижимать струны и выбирать высоту тона инструмента.",
      "дают музыканту место, чтобы прижимать струны и выбирать высоту тона инструмента.")),
    (("allows the musician room to stop the string and select the pitch of the instrument.",
      "allow the musician room to stop the string and select the pitch of the instrument."),
     ("даёт музыканту место, чтобы прижимать струну и выбирать высоту тона инструмента.",
      "дают музыканту место, чтобы прижимать струну и выбирать высоту тона инструмента.")),
    (("is used by the musician to send air into the instrument.", "are used by the musician to send air into the instrument."),
     ("служит музыканту, чтобы вдувать воздух в инструмент.", "служат музыканту, чтобы вдувать воздух в инструмент.")),
    (("is the body of the instrument.", "are the body of the instrument."),
     ("служит корпусом инструмента.", "служат корпусом инструмента.")),
    (("is used by the musician to control the steady flow of air through the instrument.",
      "are used by the musician to control the steady flow of air through the instrument."),
     ("помогает музыканту поддерживать ровный поток воздуха через инструмент.",
      "помогают музыканту поддерживать ровный поток воздуха через инструмент.")),
    (("is used by the musician to select the pitch of the instrument.", "are used by the musician to select the pitch of the instrument."),
     ("служит музыканту, чтобы выбирать высоту тона инструмента.", "служат музыканту, чтобы выбирать высоту тона инструмента.")),
    (("produces a constant pitch with the flow of air out of the instrument.",
      "produce a constant pitch with the flow of air out of the instrument."),
     ("даёт постоянный тон потоком воздуха из инструмента.", "дают постоянный тон потоком воздуха из инструмента.")),
    (("is used by the musician to strike the instrument and produce sound.",
      "are used by the musician to strike the instrument and produce sound."),
     ("служит музыканту, чтобы ударять по инструменту и извлекать звук.",
      "служат музыканту, чтобы ударять по инструменту и извлекать звук.")),
    (("is stretched over the instrument and used to produce sound.", "are stretched over the instrument and used to produce sound."),
     ("натянута на инструмент и служит для извлечения звука.", "натянуты на инструмент и служат для извлечения звука.")),
    (("is used to support the instrument.", "are used to support the instrument."),
     ("служит опорой инструменту.", "служат опорой инструменту.")),
    (("makes up the bulk of the instrument.", "make up the bulk of the instrument."),
     ("составляет основу инструмента.", "составляют основу инструмента.")),
]


def piece_rows():
    rows = []
    for en, (nom, dat, ins, num) in PIECE.items():
        rows.append((f"{I} {en}", f"{nom} {{1:gen}}"))
        # the piece as an item, with its material: "rock salt zethruk yokes"
        rows.append((f"{{2:np}} {I} {en}", f"{nom} {{1:gen}} из {{2:gen}}"))
        for (sg, pl), (ru_sg, ru_pl) in PRED:
            ru = ru_sg if num == "s" else ru_pl
            # "натянута" agrees with the noun: a masculine/neuter head
            if num == "s" and nom.split()[-1][-1] not in "аяь" and ru.startswith("натянута"):
                ru = ru.replace("натянута", "натянут" if nom[-1] != "о" else "натянуто", 1)
            for en_v in (sg, pl):
                rows.append((f"The {I} {en} {en_v}", f"{nom.capitalize()} {{1:gen}} {ru}"))
            for sh, sh_ru in SHAPE.items():
                for en_v in (sg, pl):
                    rows.append((f"The {sh} {I} {en} {en_v}", f"{nom.capitalize()} {{1:gen}} {sh_ru} {ru}"))
        rows.append((f"The strings of the instrument are attached to the {I} {en}.", f"Струны инструмента крепятся к {dat} {{1:gen}}."))
        rows.append((f"The musician uses the {I} {en} to select the pitch as the air leaves the instrument.",
                     f"Музыкант выбирает высоту тона {ins} {{1:gen}}, когда воздух выходит из инструмента."))
    return rows


def timbre_rows():
    rows = []
    for n in (4, 3, 2, 1):
        slots_en = " ".join(f"{{{k}:@itim}}" for k in range(2, 2 + n))
        slots_ru = " ".join(f"{{{k}}}" for k in range(2, 2 + n))
        for art in ("a", "an"):
            rows.append((f"The instrument has {art} {slots_en} timbre.", f"Инструмент имеет {slots_ru} тембр."))
            rows.append((f"At all pitches, the instrument has {art} {slots_en} timbre.", f"На всех тонах инструмент имеет {slots_ru} тембр."))
            rows.append((f"The {{1:@ireg}} register has {art} {slots_en} timbre.", f"{{1}} регистр имеет {slots_ru} тембр."))
            rows.append((f"The {{1:@ireg}} register begins at {{9:@ipitch}} pitch and has {art} {slots_en} timbre.",
                         f"{{1}} регистр начинается с {{9}} тона и имеет {slots_ru} тембр."))
    return rows


def range_rows():
    rows = [("It has {1:@iregs}.", "У него {1}.")]
    for amount_en, amount_ru in (("{1:@ioct} octave", "{1}"), ("{1:@iocth}-and-a-half octave", "{1}"),
                                 ("nearly {1:@ioct} octave", "почти {1}"), ("{1:@iocth} and-a-half octave", "{1}")):
        for a0, a1, a2 in itertools.product(("a", "an"), repeat=3):
            rows.append((f"The instrument has {a0} {amount_en} range going from {a1} {{2:@ipitch}} to {a2} {{3:@ipitch}} pitch.",
                         f"Инструмент охватывает {amount_ru}: от {{2}} до {{3}} тона."))
    return rows


def size(n=2):
    return f"{{{n}:@isize}} {{{n + 1}:@ihold}}"


def main_rows():
    rows, S, Sr = [], size(), "{2} {3}"
    M = lambda k: f"{{{k}:@imat}}"
    N = "{8:@inum}"
    rows.append((f"The {I} is a {S} percussion instrument.", f"{{1:nom,cap}} — {Sr} ударный инструмент."))
    rows.append((f"The {I} is an {S} percussion instrument.", f"{{1:nom,cap}} — {Sr} ударный инструмент."))
    for tail_en, tail_ru in (("with a {5} body", "с корпусом из {5}"),
                             ("with a {4:@imat} yoke and a {5} body", "с перекладиной из {4} и корпусом из {5}"),
                             ("with a {4:@imat} frame and a {5} body", "с рамой из {4} и корпусом из {5}"),
                             ("with a {4:@imat} neck connecting to a {5} body", "с грифом из {4}, соединённым с корпусом из {5}")):
        en = f"The {I} is a {S} {M(6)}-stringed instrument {tail_en.replace('{5}', M(5))}."
        rows.append((en, f"{{1:nom,cap}} — {Sr} струнный инструмент со струнами из {{6}} {tail_ru}."))
    for mat_en, mat_ru in ((f" {M(5)}", " из {5}"), ("", "")):
        rows.append((f"The {I} is a {S}{mat_en} musical instrument.", f"{{1:nom,cap}} — {Sr} музыкальный инструмент{mat_ru}."))
        rows.append((f"The {I} is a {S}{mat_en} musical instrument which houses {N} {M(6)} strings.",
                     f"{{1:nom,cap}} — {Sr} музыкальный инструмент{mat_ru}, внутри которого струны из {{6}} ({{8}} шт.)."))
        rows.append((f"The {I} is a {S}{mat_en} musical instrument above which hang {N} {M(6)} bells.",
                     f"{{1:nom,cap}} — {Sr} музыкальный инструмент{mat_ru}, над которым висят колокола из {{6}} ({{8}} шт.)."))
        for dev_en, dev_ru in (("bellows to pressurize air, ultimately blowing it", "мехи из {7}, нагнетающие воздух, который продувается"),
                               ("pump to send water into a chamber, ultimately supplying air to blow",
                                "насос из {7}, подающий воду в камеру, откуда воздух продувается")):
            rows.append((f"The {I} is a {S}{mat_en} musical instrument which uses a {{7:@imat}} {dev_en} through any of {N} {M(6)} pipes.",
                         f"{{1:nom,cap}} — {Sr} музыкальный инструмент{mat_ru}; в нём {dev_ru} через любую из труб из {{6}} ({{8}} шт.)."))
    bores = {"": "", "conical ": "конических ", "cylindrical ": "цилиндрических ", "closed ": "закрытых ",
             "closed cylindrical ": "закрытых цилиндрических "}
    for mat_en, mat_ru in ((f" {M(5)}", " из {5}"), ("", "")):
        for b_en, b_ru in bores.items():
            for bell_en, bell_ru in (("", ""), (" with flared bells", " с раструбами")):
                for reed_en, reed_ru in ((", fitted with free reeds", " со свободными язычками"), ("", "")):
                    rows.append((f"The {I} is a {S}{mat_en} wind instrument consisting of a central wind chest and {N} {b_en}{M(6)} pipes{bell_en}{reed_en}.",
                                 f"{{1:nom,cap}} — {Sr} духовой инструмент{mat_ru} из центральной воздушной камеры и {b_ru}труб из {{6}}{bell_ru}{reed_ru} ({{8}} шт.)."))
                    rows.append((f"The {I} is a {S}{mat_en} wind instrument consisting of {N} adjacent {b_en}{M(6)} pipes{bell_en}{reed_en}.",
                                 f"{{1:nom,cap}} — {Sr} духовой инструмент{mat_ru} из соседних {b_ru}труб из {{6}}{bell_ru}{reed_ru} ({{8}} шт.)."))
        for dev in ("blowpipe", "bellows"):
            dev_ru = {"blowpipe": "вдувной трубкой", "bellows": "мехами"}[dev]
            rows.append((f"The {I} is a {S}{mat_en} wind instrument through which constant air flow is maintained by use of a {{6:@imat}} bag, itself supplied by a {{7:@imat}} {dev}.",
                         f"{{1:nom,cap}} — {Sr} духовой инструмент{mat_ru}: ровный поток воздуха в нём держит мешок из {{6}}, который наполняется {dev_ru} из {{7}}."))
    kinds = {"closed cylindrical ": "закрытый цилиндрический ", "cylindrical bore ": "цилиндрический ", "conical bore ": "конический ",
             "globular ": "шарообразный ", "double-tube ": "двуствольный ", "cylindrical ": "цилиндрический ", "conical ": "конический ", "": ""}
    for k_en, k_ru in kinds.items():
        for bell_en, bell_ru in (("", ""), (" with a flared bell", " с раструбом"), (" with flared bells", " с раструбами")):
            rows.append((f"The {I} is a {S} {k_en}{M(5)} wind instrument{bell_en}.", f"{{1:nom,cap}} — {Sr} {k_ru}духовой инструмент из {{5}}{bell_ru}."))
    for h_en, h_ru in (("looping", "изогнутый петлёй"), ("straight", "прямой"), ("curved", "изогнутый")):
        rows.append((f"The {I} is a {S} {h_en} {M(5)} horn.", f"{{1:nom,cap}} — {Sr} {h_ru} рог из {{5}}."))
    return rows


def consist_rows():
    rows = []
    sg = {"chime": "колокольчика", "triangle": "треугольника", "bell": "колокола", "bowl": "чаши", "ring": "кольца",
          "bar": "бруска", "block": "колоды", "drum": "барабана"}
    pl = {"chimes": "колокольчиков", "triangles": "треугольников", "bells": "колоколов", "bowls": "чаш", "rings": "колец",
          "bars": "брусков", "blocks": "колод", "drums": "барабанов"}
    for en, ru in sg.items():
        for art in ("a", "an"):
            rows.append((f"It consists of {art} {{5:@imat}} {en}.", f"Состоит из {ru} из {{5}}."))
            rows.append((f"It consists of {art} {{5:@imat}} {en} which rests on a {{6:@imat}} stand.", f"Состоит из {ru} из {{5}} на подставке из {{6}}."))
            rows.append((f"It consists of {art} hourglass {{5:@imat}} {en} with a {{4:@imat}} head.", f"Состоит из {ru} из {{5}} в форме песочных часов с мембраной из {{4}}."))
            rows.append((f"It consists of {art} hourglass {{5:@imat}} {en} with a {{4:@imat}} head which rests on a {{6:@imat}} stand.",
                         f"Состоит из {ru} из {{5}} в форме песочных часов с мембраной из {{4}} на подставке из {{6}}."))
            rows.append((f"It consists of {art} {{5:@imat}} {en} with a {{4:@imat}} head.", f"Состоит из {ru} из {{5}} с мембраной из {{4}}."))
            rows.append((f"It consists of {art} {{5:@imat}} {en} with a {{4:@imat}} head which rests on a {{6:@imat}} stand.",
                         f"Состоит из {ru} из {{5}} с мембраной из {{4}} на подставке из {{6}}."))
    for en, ru in pl.items():
        N = "{8:@inum}"
        rows.append((f"It consists of {N} {{5:@imat}} {en} attached to a {{6:@imat}} stand.", f"Состоит из {ru} из {{5}} ({{8}} шт.) на подставке из {{6}}."))
        rows.append((f"It consists of {N} {{5:@imat}} {en}.", f"Состоит из {ru} из {{5}} ({{8}} шт.)."))
        for shape in ("hourglass ", ""):
            sh_ru = " в форме песочных часов" if shape else ""
            rows.append((f"It consists of {N} {shape}{{5:@imat}} {en} with {{4:@imat}} heads.", f"Состоит из {ru} из {{5}}{sh_ru} с мембранами из {{4}} ({{8}} шт.)."))
            rows.append((f"It consists of {N} {shape}{{5:@imat}} {en} with {{4:@imat}} heads which rest on a {{6:@imat}} stand.",
                         f"Состоит из {ru} из {{5}}{sh_ru} с мембранами из {{4}} ({{8}} шт.) на подставке из {{6}}."))
    # "The musician strikes the head with a bone stick."
    obj = {"head": "мембране", "heads": "мембранам", "chime": "колокольчику", "chimes": "колокольчикам", "triangle": "треугольнику",
           "triangles": "треугольникам", "bowl": "чаше", "bowls": "чашам", "ring": "кольцу", "rings": "кольцам", "bar": "бруску",
           "bars": "брускам", "block": "колоде", "blocks": "колодам", "bell": "колоколу", "bells": "колоколам", "drum": "барабану",
           "drums": "барабанам", "instrument": "инструменту"}
    tool = {"stick": "палочкой", "mallet": "колотушкой", "hammer": "молоточком", "sticks": "палочками", "mallets": "колотушками",
            "hammers": "молоточками"}
    acc = {"head": "мембрану", "heads": "мембраны", "chime": "колокольчик", "chimes": "колокольчики", "triangle": "треугольник",
           "triangles": "треугольники", "bowl": "чашу", "bowls": "чаши", "ring": "кольцо", "rings": "кольца", "bar": "брусок",
           "bars": "бруски", "block": "колоду", "blocks": "колоды", "bell": "колокол", "bells": "колокола", "drum": "барабан",
           "drums": "барабаны", "instrument": "инструмент"}
    for o, o_ru in obj.items():
        rows.append((f"The musician strikes the {o}.", f"Музыкант ударяет по {o_ru}."))
        rows.append((f"The musician plucks the {o}.", f"Музыкант защипывает {acc[o]}."))
        rows.append((f"The musician shakes the {o}.", f"Музыкант трясёт {acc[o]}."))
        for t, t_ru in tool.items():
            art = "a " if not t.endswith("s") else ""
            rows.append((f"The musician strikes the {o} with {art}{{5:@imat}} {t}.", f"Музыкант ударяет по {o_ru} {t_ru} из {{5}}."))
            rows.append((f"The musician scrapes the {o} with {art}{{5:@imat}} {t}.", f"Музыкант скребёт {acc[o]} {t_ru} из {{5}}."))
    return rows


def string_rows():
    rows = []
    lead = {"The strings are suspended from the yoke down to the body and": "Струны натянуты от перекладины к корпусу, и",
            "The strings are suspended from the frame down to the body and": "Струны натянуты от рамы к корпусу, и",
            "The strings are tied from the top of the neck down over the body and": "Струны натянуты от верха грифа над корпусом, и",
            "The instrument rests flat as": "Инструмент лежит плашмя, а"}
    acts = [("plucks the {8:@inum} strings.", "защипывает струны ({8} шт.)."),
            ("plucks the {8:@inum} main strings.", "защипывает основные струны ({8} шт.)."),
            ("picks the {8:@inum} strings with a {5:@imat} plectrum.", "играет на струнах ({8} шт.) плектром из {5}."),
            ("picks the {8:@inum} main strings with a {5:@imat} plectrum.", "играет на основных струнах ({8} шт.) плектром из {5}."),
            ("plays the {8:@inum} strings with a {5:@imat} bow.", "играет на струнах ({8} шт.) смычком из {5}."),
            ("plays the {8:@inum} main strings with a {5:@imat} bow.", "играет на основных струнах ({8} шт.) смычком из {5}."),
            ("strikes the {8:@inum} strings with {5:@imat} hammers.", "ударяет по струнам ({8} шт.) молоточками из {5}."),
            ("strikes the {8:@inum} main strings with {5:@imat} hammers.", "ударяет по основным струнам ({8} шт.) молоточками из {5}."),
            ("plucks the string.", "защипывает струну."), ("plucks the main string.", "защипывает основную струну."),
            ("picks the string with a {5:@imat} plectrum.", "играет на струне плектром из {5}."),
            ("plays the string with a {5:@imat} bow.", "играет на струне смычком из {5}."),
            ("strikes the string with {5:@imat} hammers.", "ударяет по струне молоточками из {5}.")]
    for l_en, l_ru in lead.items():
        for a_en, a_ru in acts:
            rows.append((f"{l_en} the musician {a_en}", f"{l_ru} музыкант {a_ru}"))
    for what, ru in (("strings", "струны"), ("bells", "колокола")):
        for ped_en, ped_ru in (("", ""), (" and a pedalboard", " и педальную клавиатуру")):
            rows.append((f"The musician uses a {{5:@imat}} keyboard{ped_en} to select which of these {what} are {{9:@istrike}}.",
                         f"Музыкант выбирает, какие {ru} {{9}}, с помощью клавиатуры из {{5}}{ped_ru}."))
    for ped_en, ped_ru in (("", ""), (" and a pedalboard", " и педальной клавиатуре")):
        rows.append((f"The musician directs air through chosen pipes by playing a {{5:@imat}} keyboard{ped_en}.",
                     f"Музыкант направляет воздух в нужные трубы, играя на клавиатуре из {{5}}{ped_ru}."))
    rows.append(("The musician uses a {5:@imat} bellows to send air over interior reeds.", "Музыкант мехами из {5} гонит воздух над внутренними язычками."))
    rows.append(("The desired pitch is selected using a {5:@imat} keyboard.", "Нужная высота тона выбирается клавиатурой из {5}."))
    for how_en, how_ru in (("stopping holes", "закрывая отверстия"), ("pressing keys to stop holes", "нажимая клапаны, закрывающие отверстия")):
        rows.append((f"The musician selects the pitch by {how_en} in the {{5:@imat}} melody pipe attached to the bag.",
                     f"Музыкант выбирает высоту тона, {how_ru} мелодической трубки из {{5}}, прикреплённой к мешку."))
        rows.append((f"The musician selects the pitch by {how_en}.", f"Музыкант выбирает высоту тона, {how_ru}."))
    for bore_en, bore_ru in (("conical", "конической"), ("cylindrical", "цилиндрической")):
        for tube_en, tube_ru in (("tube", "трубка"), ("double-tube", "двойная трубка")):
            for bell_en, bell_ru in (("", ""), (" with a flared bell", " с раструбом"), (" with flared bells", " с раструбами")):
                rows.append((f"The melody pipe is a {bore_en} bore {tube_en}{bell_en}.",
                             f"Мелодическая трубка — {tube_ru} с {bore_ru} полостью{bell_ru}."))
    pitch_how = {"achieving higher and higher harmonics": "извлекая всё более высокие обертоны", "adjusting a slide": "двигая кулису",
                 "pressing valves to route air through different tube": "нажимая вентили, направляющие воздух в другие трубки",
                 "restricting air flow out of the bell": "прикрывая выход воздуха из раструба"}
    for h_en, h_ru in pitch_how.items():
        rows.append((f"The musician blows into the instrument and selects pitch by {h_en}.", f"Музыкант дует в инструмент и меняет высоту тона, {h_ru}."))
        rows.append((f"The musician selects the pitch by {h_en}.", f"Музыкант выбирает высоту тона, {h_ru}."))
        for also_en, also_ru in (("stop holes", "закрывать отверстия"), ("press keys to stop holes", "нажимать клапаны, закрывающие отверстия")):
            rows.append((f"The musician selects the pitch by {h_en} and can also {also_en}.",
                         f"Музыкант выбирает высоту тона, {h_ru}, а также может {also_ru}."))
    for part_en, part_ru in (("body", "корпусу"), ("neck", "грифу")):
        rows.append((f"The musician can alter the pitch of a string by stopping it against the {part_en}.",
                     f"Музыкант может менять высоту тона струны, прижимая её к {part_ru}."))
    nom = {"extremely low": "предельно низкий", "very low": "очень низкий", "low": "низкий", "mid-low": "пониженный",
           "middle": "средний", "mid-high": "повышенный", "high": "высокий", "very high": "очень высокий",
           "extremely high": "предельно высокий"}
    for p_en, p_ru in nom.items():
        for art in ("a", "an"):
            rows.append((f"The instrument has {art} single {p_en} pitch.", f"У инструмента один тон — {p_ru}."))
    rows.append(("A drone string is occasionally plucked.", "Бурдонную струну иногда защипывают."))
    rows.append(("{8:@inumc} drone strings are occasionally plucked.", "Бурдонные струны ({8} шт.) иногда защипывают."))
    rows.append(("Another string vibrates in sympathy and is rarely played itself.", "Ещё одна струна резонирует и сама почти не звучит."))
    rows.append(("{8:@inumc} other strings vibrate in sympathy and are rarely played themselves.",
                 "Другие струны ({8} шт.) резонируют и сами почти не звучат."))
    rows.append(("A {5:@imat} drone pipe provides constant accompaniment.", "Бурдонная трубка из {5} даёт постоянное сопровождение."))
    for n, ru in (("Two", "Две"), ("Three", "Три"), ("Four", "Четыре"), ("Five", "Пять")):
        rows.append((f"{n} {{5:@imat}} drone pipes provide constant accompaniment.", f"{ru} бурдонные трубки из {{5}} дают постоянное сопровождение."))
    return rows


def tables():
    out = []
    out += [f"@imat:{en}\t{ru}" for en, ru in MAT.items()]
    out += [f"@isize:{en}\t{ru}" for en, ru in SIZE.items()]
    out += [f"@ihold:{en}\t{ru}" for en, ru in HOLD.items()]
    out += [f"@ipitch:{en}\t{ru}" for en, ru in PITCH.items()]
    out += [f"@itim:{en}\t{ru}" for en, ru in TIMBRE.items()]
    out += [f"@ireg:{en}\t{ru}" for en, ru in REG.items()]
    out += [f"@ioct:{en}\t{ru}" for en, ru in OCT.items()]
    out += [f"@iocth:{en}\t{ru}" for en, ru in OCT_HALF.items()]
    out += [f"@iregs:{en} registers\t{ru}" for en, ru in REGS.items()]
    out += [f"@istrike:{en}\t{ru}" for en, ru in (("struck", "звучат от удара"), ("plucked", "защипываются"))]
    out += [f"@inum:{num_word(n)}\t{n}" for n in range(1, 1000)]
    out += [f"@inumc:{num_word(n).capitalize()}\t{n}" for n in range(1, 1000)]
    with open("data/m1/s048_instruments.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def main():
    tables()
    rows = piece_rows() + timbre_rows() + range_rows() + main_rows() + consist_rows() + string_rows()
    seen, uniq = set(), []
    for en, ru in rows:
        if en not in seen:
            seen.add(en)
            uniq.append((en, ru))
    uniq.sort(key=lambda r: -len(r[0]))  # first match wins: longer templates first
    with open("data/patterns_instruments.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# generated by tools/gen_instruments.py from the exe instrument grammar; do not edit\n")
        for en, ru in uniq:
            f.write(f"{en}\t{ru}\n")
    print(len(uniq), "patterns")


main()
