"""Adventure-mode talk from data/vanilla/vanilla_text/objects/text_*.txt (TEXT_SET pieces the game joins into replies).
Writes data/patterns_talk.tsv (whole lines with slots) and data/m1/s045_talk.tsv (tables @gw1/@gw2/@ta/@prosub and lone pieces).
Every row also gets a capitalized variant and a variant with a final period: the game starts a reply with a piece
or ends it with one. Past tense is built without the speaker's gender ("Когда-то моим делом была охота").
Usage: python tools/gen_talk.py; the check at the end fails if a TEXT_SET line has no row here."""
import glob, os, re

GAME = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla\vanilla_text\objects"
YEARS = " Лет на этом поприще: {n}."

def cap(s):
    return s[:1].upper() + s[1:]

# (en, ru) whole lines; slots use the engine kinds
LINES = [
    ("seek out {1:any} at {2:any} over in {3:any}", "разыщите {1:acc}: {2:nom}, поселение {3:nom}"),
    ("seek out {1:any} here in {2:any} at {3:any}", "разыщите {1:acc} здесь, в поселении {2:nom}: {3:nom}"),
    ("seek out {1:any} here in {2:any}", "разыщите {1:acc} здесь, в поселении {2:nom}"),
    ("seek out {1:any} over in {2:any}", "разыщите {1:acc} в поселении {2:nom}"),
    ("seek out {1:any}, wherever he might be", "разыщите {1:acc}, где бы он ни был"),
    ("seek out {1:any}, wherever she might be", "разыщите {1:acc}, где бы она ни была"),
    ("seek out {1:any}, wherever it might be", "разыщите {1:acc}, где бы оно ни было"),
    ("seek out {1:any}, wherever they might be", "разыщите {1:acc}, где бы они ни были"),
    ("{1:any} might have a task for you", "возможно, у {1:gen} найдётся для вас задание"),
    ("I have taken down {1:num} {2:np} while stalking {3:any}.", "Моя добыча в краях {3}: {2:nom} ({1} шт.)."),
    ("It is said that the {1:tr} of {2:any} can be thought of as the antithesis of {3:tr} for the glory of {4:any}.",
     "Говорят, что {1} здания {2} можно считать противоположностью стихии «{3}» во славу {4:gen}."),
    ("It is said that the {1:tr} of {2:any} can allow one to experience {3:tr} for the glory of {4:any}.",
     "Говорят, что {1} здания {2} позволяет познать стихию «{3}» во славу {4:gen}."),
    ("It is said that the {1:tr} of {2:any} can bring one near to {3:tr} for the glory of {4:any}.",
     "Говорят, что {1} здания {2} приближает к стихии «{3}» во славу {4:gen}."),
    ("It is said that the {1:tr} of {2:any} can remind one of {3:tr} for the glory of {4:any}.",
     "Говорят, что {1} здания {2} напоминает о стихии «{3}» во славу {4:gen}."),
    ("It is said that the {1:tr} of {2:any} can be thought of as a representation of {3:tr} for the glory of {4:any}.",
     "Говорят, что {1} здания {2} можно считать воплощением стихии «{3}» во славу {4:gen}."),
    ("I'm {1:num}!", "Мне {1}!"),
    ("I am a {1:np}.", "Я {1:nom}."),
    ("I am an {1:np}.", "Я {1:nom}."),
    ("This is my {1:tr} year as a {2:np}.", "Я {2:nom}, и это мой {1} год на этом поприще."),
    ("This is my {1:tr} year as an {2:np}.", "Я {2:nom}, и это мой {1} год на этом поприще."),
    ("{1:@prosub} is also my {2:np}", "{1} также приходится мне {2:ins}"),
    ("he was also my {1:np}", "он также приходился мне {1:ins}"),
    ("she was also my {1:np}", "она также приходилась мне {1:ins}"),
    ("it was also my {1:np}", "оно также приходилось мне {1:ins}"),
    ("I have a {1:np} named {2:any}", "у меня есть {1:nom} по имени {2}"),
    ("I have an {1:np} named {2:any}", "у меня есть {1:nom} по имени {2}"),
    ("I had a {1:np} named {2:any}", "{1:nom} по имени {2} — моя родня, увы, уже в могиле"),
    ("I had an {1:np} named {2:any}", "{1:nom} по имени {2} — моя родня, увы, уже в могиле"),
    ("my {1:np} is named {2:any}", "{1:nom} у меня — {2}"),
    ("my {1:np} was named {2:any}", "{1:nom} у меня — {2}, увы, уже в могиле"),
    ("Greetings.  My name is {1:any}.", "Приветствую. Меня зовут {1}."),
    ("I am {1:any}.  Can I be of some help?", "Я — {1}. Чем могу помочь?"),
    ("I am {1:any}.  How can I be of service?", "Я — {1}. Чем могу служить?"),
    ("Ah, hello.  I'm {1:any}.", "А, здравствуйте. Я — {1}."),
    ("Hello, {1:np}.  I am {2:any}.", "Здравствуй, {1:nom}. Я — {2}."),
    ("{1:any}...  your parents must have been interesting!", "{1}... у ваших родителей, должно быть, интересный вкус!"),
    ("You know, you don't meet many people with the name {1:any}.", "Знаете, не так уж много людей носят имя {1}."),
    ("So, {1:any}...   {2:any}, was it?", "Итак, {1}... {2}, верно?"),
    ("{1:any}.  Does that mean something?", "{1}. Это что-то значит?"),
    ("{1:any}.  I can't say I've heard that before.", "{1}. Такого имени мне ещё слышать не доводилось."),
    ("Praise be to {1:any}.", "Хвала {1:dat}."),
    ("Praise {1:tr}.", "Слава тебе, {1}!"),
    ("Life is, in a word, {1:tr}.", "Жизнь, одним словом, — это {1}."),
    ("This servant of {1:any} greets you.", "Слуга {1:gen} приветствует вас."),
    ("This servant of {1:tr} greets you.", "Вас приветствует служитель божества, чья стихия — {1}."),
    ("It is I that felled {1:any} the {2:np}.", "Это моя рука сразила {2:acc} {1:acc}."),
    ("I hunt great beasts in {1:any}.", "Я охочусь на крупного зверя в краях {1}."),
    ("I have hunted great beasts in {1:any} for {2:num} of my years.", "Я охочусь на крупного зверя в краях {1}." + YEARS.format(n="{2}")),
    ("I seek fortune and glory by offering my skill at arms in {1:any}.", "Я ищу богатства и славы, предлагая своё воинское умение в краях {1}."),
    ("I have sought fortune and glory by offering my skill at arms in {1:any} for {2:num} of my years.",
     "Я ищу богатства и славы, предлагая своё воинское умение в краях {1}." + YEARS.format(n="{2}")),
    ("I was a hunter of mighty beasts for {1:num} of my years.", "Когда-то моим делом была охота на могучих зверей." + YEARS.format(n="{1}")),
    ("I sought fortune and glory by offering my skill at arms for {1:num} of my years.",
     "Когда-то моим делом было воинское ремесло ради богатства и славы." + YEARS.format(n="{1}")),
    ("I was once a {1:np}.", "В прошлом я — {1:nom}."),
    ("I was once an {1:np}.", "В прошлом я — {1:nom}."),
    ("I was a {1:np} for {2:num} of the years of my life.", "В прошлом я — {1:nom}." + YEARS.format(n="{2}")),
    ("I was an {1:np} for {2:num} of the years of my life.", "В прошлом я — {1:nom}." + YEARS.format(n="{2}")),
    ("For {1:num} of my years, I rescued lost children.", "Когда-то моим призванием было спасать потерявшихся детей." + YEARS.format(n="{1}")),
    ("I sought great treasures for {1:num} of my years.", "Когда-то моим делом были поиски великих сокровищ." + YEARS.format(n="{1}")),
    ("For {1:num} of my years, I wandered the wilds.", "Когда-то моим делом были странствия по диким землям." + YEARS.format(n="{1}")),
    ("I rescue lost children and bring them back to {1:any}.", "Я спасаю потерявшихся детей и возвращаю их в края {1}."),
    ("For {1:num} of my years, I have been rescuing lost children and bringing them back to {2:any}.",
     "Я спасаю потерявшихся детей и возвращаю их в края {2}." + YEARS.format(n="{1}")),
    ("I seek treasures and bring them back to {1:any}.", "Я ищу сокровища и доставляю их в края {1}."),
    ("I seek treasures and bring them back to {1:any} and have done so for {2:num} of the years of my life.",
     "Я ищу сокровища и доставляю их в края {1}." + YEARS.format(n="{2}")),
    ("I wander {1:any}.", "Я странствую по краям {1}."),
    ("I have wandered {1:any} for {2:num} of my years.", "Я странствую по краям {1}." + YEARS.format(n="{2}")),
    ("Welcome to {1:any}.  Praise be to {2:any}!", "Добро пожаловать: {1}. Хвала {2:dat}!"),
    ("Welcome to {1:any}.  Praise be to {2:tr}!", "Добро пожаловать: {1}. Хвала божеству, чья стихия — {2}!"),
    ("As a member of {1:any}, you can now seek the higher mysteries of {2:any}.", "Как член общины {1}, вы теперь можете постигать высшие тайны {2:gen}."),
    ("As a member of {1:any}, you can now seek the higher mysteries of {2:tr}.", "Как член общины {1}, вы теперь можете постигать высшие тайны божества, чья стихия — {2}."),
]

# lone pieces (dict rows): what a TEXT_SET line says when the game shows it on its own
PIECES = {
    "Who dares to enter my house?  I curse you!": "Кто смеет входить в мой дом? Проклинаю!",
    "whose cries for mercy went unheeded by my wrath": "чьи мольбы о пощаде не смягчили мой гнев",
    "whose insignificant name I struggle to recall": "чьё ничтожное имя мне едва вспомнить",
    "a spineless slug who was crushed under my might": "бесхребетный слизняк, раздавленный моей мощью",
    "whom I buried alive under a mountain of hatred": "кого заживо погребла гора моей ненависти",
    "who lies dead, now only an embarrassing memory": "кто ныне в могиле — лишь постыдное воспоминание",
    "who sought my praise, only to be rejected in death": "кто искал моей похвалы, но обрёл лишь смерть",
    "once revered by those who didn't know any better": "кого когда-то почитали те, кто не знал лучшего",
    "Hellooo!": "Приве-е-ет!",
    "Look at you!": "Ты только посмотри на себя!",
    "A baby!  How adorable!": "Малыш! Какая прелесть!",
    "I am a guard.": "Я из стражи.",
    "Don't start any trouble.": "Не нарывайтесь на неприятности.",
    "I have no family to speak of": "семьи у меня, считай, нет",
    "In the past, I hunted great beasts.": "Когда-то моим делом была охота на крупного зверя.",
    "In the past, I sought fortune and glory by offering my skill at arms.": "Когда-то моим делом было воинское ремесло ради богатства и славы.",
    "Once it was my calling to rescue lost children.": "Когда-то моим призванием было спасать потерявшихся детей.",
    "I once sought great treasures.": "Когда-то моим делом были поиски великих сокровищ.",
    "I once wandered the wilds.": "Когда-то моим делом были странствия по диким землям.",
    "wonderful!": "чудесно!",
    "I'm thrilled to hear that.": "Какая радостная весть.",
    "I'm pleased to hear that.": "Приятно это слышать.",
    "that is good news.": "это хорошая новость.",
    "that is wonderful news.": "это чудесная новость.",
    "this is encouraging.": "это обнадёживает.",
    "very good.": "очень хорошо.",
    "I'm proud of you.": "Я горжусь вами.",
    "that is a good turn of affairs.": "дела принимают хороший оборот.",
    "I am a soldier.": "Я служу в войске.",
    "Prepare to die!": "Готовься к смерти!",
    "fantastic!": "великолепно!",
    # architectural elements after "It is said that the ..." (the game's list is not in the data files; likely ones)
    "spire": "шпиль", "dome": "купол", "tower": "башня", "columns": "колонны", "pillars": "столпы", "arches": "арки",
    "facade": "фасад", "windows": "окна", "walls": "стены", "gate": "врата", "foundation": "основание", "roof": "кровля",
    "altar": "алтарь", "courtyard": "двор", "buttresses": "контрфорсы", "vault": "свод", "nave": "неф",
    "Death": "Смерть", "Loss": "Потеря", "Ruin": "Гибель", "Sleep": "Сон", "the Afterlife": "загробный мир",
    "the End": "конец", "the Grave": "могила", "death": "смерть",
    "lord": "владыка", "master": "повелитель", "slayer": "убийца", "strangler": "душитель",
    "Annihilation": "Уничтожение", "Bereavement": "Утрата", "Demise": "Кончина", "Departure": "Уход", "Doom": "Рок",
    "Dying": "Умирание", "Eternal Rest": "Вечный покой", "Expiration": "Истечение", "Extinction": "Угасание",
    "Mortality": "Смертность", "Immortality": "Бессмертие", "Oblivion": "Забвение", "Parting": "Расставание", "Ruination": "Разорение",
    "bane": "погибель", "conqueror": "покоритель", "foe": "враг", "killer": "убийца", "nemesis": "заклятый враг",
    "vanquisher": "победитель", "murderer": "убийца", "crusher": "сокрушитель", "extinguisher": "истребитель",
    "can be thought of as the antithesis of": "можно считать противоположностью",
    "can allow one to experience": "позволяет познать",
    "can bring one near to": "приближает к",
    "can remind one of": "напоминает о",
    "can be thought of as a representation of": "можно считать воплощением",
}

# farewell at a temple: [gw1] [gw2] [gw3]; gw2 always leads into an infinitive
GW1 = {"upon arising in the mornings,": "просыпаясь по утрам,", "when going on a long journey,": "отправляясь в долгий путь,",
       "before retiring in the evening,": "отходя ко сну,", "as sure as I am here now,": "верно, как то, что я стою здесь,",
       "and lo,": "и вот,", "it cannot be said enough;": "этого не повторишь слишком часто:",
       "these are dangerous times, so": "времена опасные, так что", "I say again": "повторю:", "yes,": "да,",
       "before every meal,": "перед каждой трапезой", "whenever the tide turns,": "когда судьба переменчива,",
       "when you return to this place,": "вернувшись сюда,", "when you arrive at your destination,": "добравшись до цели,",
       "at this juncture in your life,": "на этом жизненном перепутье"}
GW2 = {"don't forget to": "не забывайте", "always remember to": "всегда помните, что нужно", "it would be wise to": "было бы мудро",
       "you should": "вам следует", "you must": "вы должны", "prudence demands that you": "благоразумие велит",
       "even for a moment": "хоть на миг стоит", "follow my advice and": "по моему совету стоит",
       "heed my words and": "внемлите: нужно", "remember to": "не забывайте", "show devotion and": "проявите усердие: нужно"}
TA = {"simply": "просто", "it is enough to": "достаточно", "your task is simple;": "ваша задача проста:", "just": "только",
      "all you need is to": "нужно лишь"}
GW3 = [("speak the praises of", "восхвалять", "acc", "восхвалять божество"), ("go with", "идти с", "ins", "идти с божеством"),
       ("put your faith in", "уповать на", "acc", "уповать на божество"), ("experience", "познать", "acc", "познать божество"),
       ("consider", "помыслить о", "prep", "помыслить о божестве"), ("give yourself to", "посвятить себя", "dat", "посвятить себя божеству")]
PROSUB = {"he": "он", "she": "она", "it": "оно", "they": "они"}

# a slot after these words is a place or a group (declined as a thing); any other name is a person or a god
PLACE_BEFORE = re.compile(r"(\bin|\bat|back to|Welcome to|member of|the \{1:tr\} of|\bwander|stalking) $")

def persons(en):
    out, last = [], 0
    for m in re.finditer(r"\{(\d):any\}", en):
        out.append(en[last:m.start()])
        out.append(m.group(0) if PLACE_BEFORE.search(en[:m.start()]) else "{%s:unit}" % m.group(1))
        last = m.end()
    return "".join(out) + en[last:]

def variants(en, ru):
    en = persons(en)
    out = [(en, ru)]
    if en[:1].islower():
        out.append((cap(en), cap(ru)))
    for e, r in list(out):
        if e[-1:].isalpha() or e.endswith("}"):
            out.append((e + ".", r + "."))
    return out

# adventure-mode messages to the player: exe pieces "You drink the " + object (work/exe_runs.txt); the object is
# a creature or an item with or without an article, the line may end in ".", "!" or nothing
YOU = [("You drink", "Вы пьёте {1:acc}"), ("You eat", "Вы едите {1:acc}"), ("You drop", "Вы бросаете {1:acc}"),
       ("You chop down", "Вы срубаете {1:acc}"), ("You heat", "Вы нагреваете {1:acc}"), ("You lick", "Вы облизываете {1:acc}"),
       ("You feed on", "Вы питаетесь: {1:nom}"), ("You fill your", "Вы наполняете {1:acc}"),
       ("You gain possession of", "Теперь у вас {1:nom}"), ("You maintain possession of", "У вас остаётся {1:nom}"),
       ("You fail to grab", "Вам не удаётся схватить {1:acc}"),
       ("You do not have a free grasp for", "Нет свободной руки, чтобы взять {1:acc}"),
       ("You don't have any ammunition for", "Нет боеприпасов для: {1:nom}"),
       ("You cannot travel through", "Нельзя пройти через {1:acc}"), ("You begin to throw", "Вы начинаете метать {1:acc}"),
       ("You butcher", "Вы разделываете {1:acc}"), ("You cease nocking", "Вы перестаёте накладывать на тетиву {1:acc}"),
       ("You draw", "Вы достаёте {1:acc}"), ("You empty", "Вы опорожняете {1:acc}"), ("You enter", "Вы входите: {1:nom}"),
       ("You fail to mount", "Вам не удаётся оседлать {1:acc}"), ("You cannot mount", "Нельзя оседлать {1:acc}"),
       ("You pack", "Вы упаковываете {1:acc}"), ("You prepare to shoot", "Вы готовитесь выстрелить: {1:nom}"),
       ("You pull out", "Вы достаёте {1:acc}"), ("You put on", "Вы надеваете {1:acc}"), ("You read", "Вы читаете {1:acc}"),
       ("You receive", "Вы получаете {1:acc}"), ("You shoot", "Вы выпускаете {1:acc}"), ("You smell", "Вы чуете {1:acc}"),
       ("You strap on", "Вы пристёгиваете {1:acc}"), ("You strap", "Вы пристёгиваете {1:acc}"),
       ("You take off", "Вы снимаете {1:acc}"), ("You take out", "Вы достаёте {1:acc}"), ("You hear", "Вы слышите {1:acc}"),
       ("You make", "Вы изготавливаете {1:acc}"), ("You have killed", "Вы убили {1:acc}"),
       ("You have finished working on", "Вы закончили работу: {1:nom}"), ("You have located", "Вы нашли {1:acc}"),
       ("You have discovered", "Вы обнаружили {1:acc}")]
YOU_FULL = {"You cannot construct here": "Здесь нельзя строить", "You cannot mount": "Не получается оседлать",
            "You cannot speak": "Вы не можете говорить", "You failed to dismount": "Не удалось спешиться",
            "You failed to mount": "Не удалось оседлать", "You yield": "Вы сдаётесь", "You unyield": "Вы больше не сдаётесь",
            "You roll": "Вы перекатываетесь", "You named yourself": "Вы назвали себя",
            "You refused to name yourself": "Вы отказались назвать себя",
            "You insult me with your derision": "Вы оскорбляете меня своей насмешкой",
            "You insult me with your flattery": "Вы оскорбляете меня своей лестью",
            "You truly despise life, don't you?": "Вы и правда презираете жизнь, не так ли?",
            "You wish to make an offering to our leader?": "Вы хотите преподнести дар нашему правителю?",
            "You need something of value to trade.": "Для торговли нужно что-то ценное.",
            "You do not have any stockpiles": "У вас нет складов", "You must designate a dungeon": "Нужно назначить темницу",
            "You must designate a tomb": "Нужно назначить гробницу",
            "You can also interrogate suspects.": "Также можно допрашивать подозреваемых.",
            "You feel hot/cold": "Вам жарко/холодно"}


def you_rows():
    rows = []
    for en, ru in YOU:
        for art in ("the ", "a ", "an ", "your ", ""):
            for end in (".", "!", ""):
                rows.append((f"{en} {art}{{1:unit}}{end}", ru + end))
    return rows


def main():
    pats, dic = [], []
    for en, ru in LINES:
        pats += variants(en, ru)
    pats += you_rows()
    # a full line that a file loaded after this one translates is dead here (the last row wins: tools/dedupe_dict.py)
    later = set()
    for f in sorted(glob.glob("data/m1/*.tsv")) + ["data/dict.tsv"]:
        if os.path.basename(f) > "s045_talk.tsv" or f.endswith("dict.tsv"):
            later |= {l.split("	", 1)[0] for l in open(f, encoding="utf-8")}
    for en, ru in YOU_FULL.items():
        if en not in later:
            dic.append((en, ru))
    for verb, rv, case, rv_sphere in GW3:
        # a god by name, or by a sphere ("death"): spheres stay in the nominative after "чья стихия —"
        for body_en, body_ru in ((f"{verb} {{3:any}}", f"{rv} {{3:{case}}}"), (f"{verb} {{3:tr}}", f"{rv_sphere}, чья стихия — {{3}}")):
            pats += variants(f"{{1:@gw1}} {{2:@gw2}} {body_en}", f"{{1}} {{2}} {body_ru}")
            pats += variants(f"{{2:@gw2}} {body_en}", f"{{2}} {body_ru}")
            pats += variants(f"{{1:@ta}} {body_en}", f"{{1}} {body_ru}")
            pats += variants(body_en, body_ru)
    for name, table in (("gw1", GW1), ("gw2", GW2), ("ta", TA), ("prosub", PROSUB)):
        for en, ru in table.items():
            dic += [(f"@{name}:{en}", ru), (f"@{name}:{cap(en)}", cap(ru))]
    # a piece another dictionary already translates keeps that translation (it may be tuned for other screens)
    have = set()
    for f in glob.glob("data/m1/*.tsv") + ["data/dict.tsv"]:
        if not f.endswith("s045_talk.tsv"):
            have |= {l.split("	", 1)[0].lower() for l in open(f, encoding="utf-8")}
    for f in glob.glob("data/lex/*.tsv"):
        for l in open(f, encoding="utf-8"):
            c = l.split("	")
            if c[0] in ("n", "a"):
                have |= {w.lower() for w in c[1:3]}
    for en, ru in PIECES.items():
        if en.lower() not in have:
            dic.append((en, ru))
    # first match wins and a slot takes any text: try the longer templates first
    pats.sort(key=lambda r: -len(re.sub(r"\{[^}]*\}", "", r[0])))
    seen = set()
    with open("data/patterns_talk.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# generated by tools/gen_talk.py from vanilla_text/objects/text_*.txt; do not edit\n")
        for en, ru in pats:
            if en not in seen:
                seen.add(en); f.write(f"{en}\t{ru}\n")
    with open("data/m1/s045_talk.tsv", "w", encoding="utf-8", newline="\n") as f:
        for en, ru in dic:
            f.write(f"{en}\t{ru}\n")
    # self-check: every TEXT_SET line outside the book title sets is covered by some row here
    known = {en for en, _ in LINES} | set(PIECES) | set(GW1) | set(GW2) | set(TA)
    flat = lambda s: re.sub(r"\{\d:[^}]+\}|\[[^\]]+\]", "#", s)
    known_flat = {flat(k) for k in known} | {flat(f"{v} [X]") for v, _, _, _ in GW3}
    missing = []
    for p in glob.glob(os.path.join(GAME, "text_*.txt")):
        if "book_" in p:
            continue
        for l in open(p, encoding="cp437"):
            l = l.strip()
            if l and not l.startswith(("[OBJECT", "[TEXT_SET", "text_")):
                fl = flat(l)
                if fl not in known_flat and not re.fullmatch(r"#( (is|was) also my #)?|I (have|had) # named #|my # (is|was) named #|seek out #, wherever # might be|# (is|was) also my #|It is said that the # of # # # for the glory of #\.", fl):
                    missing.append(l)
    assert not missing, missing
    print(f"patterns {len(seen)}, dict rows {len(dic)}")

main()
