"""Builds data/patterns_books.tsv: book titles from the game's text sets (vanilla_text/objects/text_book_*.txt,
read-only). [NAME] / [NO_ART_NAME] is a generated name (slot kind `name`, nominative or genitive); [ADJ] [NOUN]
next to it are name words too, so "the [ADJ] [NOUN]" is one name slot. Flag "t": the title is also translated
inside `any` slots, in «» quotes. Usage: python -I tools/gen_books.py"""
import re

SRC = "D:/steam/steamapps/common/Dwarf Fortress 975370/data/vanilla/vanilla_text/objects/"
N = "{1}"  # placeholder in the Russian column: replaced by the slot with its case

def adj(m, f, n, p):  # an adjective that agrees with the name's head
    return "{1?" + "|".join((m, f, n, p)) + "}"

RU = {
    # text_book_instruction
    "A Course on N": "Курс {1:gen}",
    "A Humble Offering to N": "Скромное подношение во славу {1:gen}",
    "A Meditation on N": "Размышление о сути {1:gen}",
    "A Record of N": "Летопись {1:gen}",
    "A Treatise on N": "Трактат о природе {1:gen}",
    "A World of N": "Мир {1:gen}",
    "About N": "О сути {1:gen}",
    "After N": "После {1:gen}",
    "Against N": "Против {1:gen}",
    "An Exploration of N": "Исследование {1:gen}",
    "An Introduction to N": "Введение в мир {1:gen}",
    "An Offering to N": "Подношение во славу {1:gen}",
    "At One With N": "В единстве с духом {1:gen}",
    "Before N": "До {1:gen}",
    "Better N": "Ещё лучше: {1:nom}",
    "Beyond N": "За пределами {1:gen}",
    "Book of N": "Книга {1:gen}",
    "Captivated by N": "Во власти {1:gen}",
    "Choose N": "Выбор в пользу {1:gen}",
    "Classic N": adj("Классический", "Классическая", "Классическое", "Классические") + " {1:nom}",
    "Commentary on N": "Комментарии о сути {1:gen}",
    "Common Sense N": "{1:nom,cap}: здравый смысл",
    "Concerning N": "Касательно {1:gen}",
    "Discourse on N": "Рассуждение о сути {1:gen}",
    "Discovering N": "Открытие {1:gen}",
    "Doubts About N": "Сомнения насчёт {1:gen}",
    "Dreams of N": "Грёзы {1:gen}",
    "Elements of N": "Основы {1:gen}",
    "Errors In N": "Ошибки {1:gen}",
    "Exploring N": "Изучение {1:gen}",
    "Explorations of N": "Исследования {1:gen}",
    "Factual N": adj("Достоверный", "Достоверная", "Достоверное", "Достоверные") + " {1:nom}",
    "For the Love of N": "Ради {1:gen}",
    "Foundations of N": "Основания {1:gen}",
    "Give Me N": "Жажда {1:gen}",
    "Great N": adj("Великий", "Великая", "Великое", "Великие") + " {1:nom}",
    "In Pursuit of N": "В поисках {1:gen}",
    "Inquiries on N": "Изыскания о сути {1:gen}",
    "Interpretations of N": "Толкования {1:gen}",
    "Introduction to N": "Введение в мир {1:gen}",
    "It All Begins With N": "Всё начинается с {1:gen}",
    "It Is N": "Это {1:nom}",
    "Journey to N": "Путешествие в мир {1:gen}",
    "Life With N": "Жизнь посреди {1:gen}",
    "Master of N": "Мастер {1:gen}",
    "Mastering N": "Овладение тайнами {1:gen}",
    "Meditations on N": "Размышления о сути {1:gen}",
    "Misconceptions About N": "Заблуждения насчёт {1:gen}",
    "More N": "Больше {1:gen}",
    "Musings on N": "Раздумья о сути {1:gen}",
    "My Thoughts on N": "Мои мысли о сути {1:gen}",
    "Mysteries of N": "Тайны {1:gen}",
    "Never Underestimate N": "Не стоит недооценивать силу {1:gen}",
    "New N": adj("Новый", "Новая", "Новое", "Новые") + " {1:nom}",
    "Of N": "О сути {1:gen}",
    "On N": "О сути {1:gen}",
    "Pathways to N": "Пути {1:gen}",
    "Principles of N": "Принципы {1:gen}",
    "Question N": "Под вопросом: {1:nom}",
    "Questions About N": "Вопросы о сути {1:gen}",
    "Records of N": "Записи {1:gen}",
    "Reflections on N": "Мысли о сути {1:gen}",
    "Secret N": adj("Тайный", "Тайная", "Тайное", "Тайные") + " {1:nom}",
    "Start Your Day With N": "Начните день с {1:gen}",
    "Strange N": adj("Странный", "Странная", "Странное", "Странные") + " {1:nom}",
    "The Art of N": "Искусство {1:gen}",
    "The Book of N": "Книга {1:gen}",
    "The Future of N": "Будущее {1:gen}",
    "The Great N": adj("Великий", "Великая", "Великое", "Великие") + " {1:nom}",
    "The Hidden Meaning of N": "Скрытый смысл {1:gen}",
    "The History of N": "История {1:gen}",
    "The Interpretation of N": "Толкование {1:gen}",
    "The Journey into N": "Путешествие в глубины {1:gen}",
    "The Knowledge of N": "Знание {1:gen}",
    "The Meaning of N": "Смысл {1:gen}",
    "The Mysteries of N": "Тайны {1:gen}",
    "The Mystery of N": "Тайна {1:gen}",
    "The Nuanced N": "Тонкости {1:gen}",
    "The Possibilities of N": "Возможности {1:gen}",
    "The Pursuit of N": "Поиски {1:gen}",
    "The Secret of N": "Секрет {1:gen}",
    "The Student's N": "{1:nom,cap} для учеников",
    "The Study of N": "Изучение {1:gen}",
    "The True N": adj("Истинный", "Истинная", "Истинное", "Истинные") + " {1:nom}",
    "The Truth About N": "Правда о сути {1:gen}",
    "The Unabridged N": "{1:nom,cap}: полное издание",
    "The Way With N": "Путь {1:gen}",
    "The Wizard's Guide to N": "Руководство волшебника: {1:nom}",
    "The World of N": "Мир {1:gen}",
    "The World Without N": "Мир без {1:gen}",
    "Thoughts on N": "Мысли о сути {1:gen}",
    "Time Spent With N": "Время в обществе {1:gen}",
    "Traditional N": adj("Традиционный", "Традиционная", "Традиционное", "Традиционные") + " {1:nom}",
    "Treatise on N": "Трактат о природе {1:gen}",
    "True N": adj("Истинный", "Истинная", "Истинное", "Истинные") + " {1:nom}",
    "Uncanny N": adj("Жуткий", "Жуткая", "Жуткое", "Жуткие") + " {1:nom}",
    "Uncovering N": "Разгадка {1:gen}",
    "Understanding N": "Понимание {1:gen}",
    "Unknown N": adj("Неведомый", "Неведомая", "Неведомое", "Неведомые") + " {1:nom}",
    "Unusual N": adj("Необычный", "Необычная", "Необычное", "Необычные") + " {1:nom}",
    "Useful N": adj("Полезный", "Полезная", "Полезное", "Полезные") + " {1:nom}",
    "Victory By N": "Победа силой {1:gen}",
    "N After The End": "{1:nom,cap} после конца",
    "N and Beyond": "{1:nom,cap} и не только",
    "N and More": "{1:nom,cap} и многое другое",
    "N and Other Topics": "{1:nom,cap} и другие темы",
    "N and Other Travesties": "{1:nom,cap} и прочие нелепости",
    "N and The Coming Troubles": "{1:nom,cap} и грядущие беды",
    "N and The Universe": "{1:nom,cap} и вселенная",
    "N Came Full Circle": "{1:nom,cap}: круг замкнулся",
    "N Explained": "{1:nom,cap}: объяснение",
    "N Exposed": "{1:nom,cap}: разоблачение",
    "N For Everyone": "{1:nom,cap} для всех",
    "N For Students": "{1:nom,cap} для учеников",
    "N For The Beginning Practitioner": "{1:nom,cap} для начинающих",
    "N In Practice": "{1:nom,cap} на практике",
    "N In The Modern Era": "{1:nom,cap} в наше время",
    "N In The Time of My Ancestors": "{1:nom,cap} во времена моих предков",
    "N In Theory": "{1:nom,cap} в теории",
    "N Interpreted": "{1:nom,cap}: толкование",
    "N Might Help": "{1:nom,cap} может помочь",
    "N Questioned": "{1:nom,cap} под вопросом",
    "N The Easy Way": "{1:nom,cap} - это просто",
    "N Uncovered": "{1:nom,cap}: тайное становится явным",
    "N Understood": "{1:nom,cap}: понимание",
    "N When It Counts": "{1:nom,cap} в решающий момент",
    "N Within Reason": "{1:nom,cap} в разумных пределах",
    "N Without Limits": "{1:nom,cap} без границ",
    "N, Abridged": "{1:nom,cap}, сокращённое издание",
    "N, My Life": "{1:nom,cap} - моя жизнь",
    "N, My Love": "{1:nom,cap} - моя любовь",
    "N: A Brief History": "{1:nom,cap}: краткая история",
    "N: A Brief Introduction": "{1:nom,cap}: краткое введение",
    "N: A New Approach": "{1:nom,cap}: новый подход",
    "N: A Quandary": "{1:nom,cap}: дилемма",
    "N: Before and After": "{1:nom,cap}: до и после",
    "N: Common Practice": "{1:nom,cap}: обычная практика",
    "N: Fact or Fiction?": "{1:nom,cap}: правда или вымысел?",
    "N: Further Musings": "{1:nom,cap}: новые раздумья",
    "N: My Only Mistake": "{1:nom,cap}: моя единственная ошибка",
    "N: Natural or Supernatural?": "{1:nom,cap}: природное или сверхъестественное?",
    "N: Principles and Practice": "{1:nom,cap}: принципы и практика",
    "N: Problems And Solutions": "{1:nom,cap}: проблемы и решения",
    "N: The Definitive Guide": "{1:nom,cap}: исчерпывающее руководство",
    "N: The Truth": "{1:nom,cap}: вся правда",
    "Can N Save The World?": "Спасёт ли мир {1:nom}?",
    "Could It Be N?": "Неужели это {1:nom}?",
    "Did N Falter?": adj("Дрогнул", "Дрогнула", "Дрогнуло", "Дрогнули") + " ли {1:nom}?",
    "Do We Understand N?": "Понимаем ли мы суть {1:gen}?",
    "Do You Know N?": "Знаете ли вы суть {1:gen}?",
    "First N, Then The World!": "Сначала {1:nom}, потом весь мир!",
    "To N and Glory!": "Во имя {1:gen} и славы!",
    "The N Book": "Книга {1:gen}",
    # text_book_art
    "N and the N2": "{1:nom,cap} и {2:nom}",
    "The N and N2": "{1:nom,cap} и {2:nom}",
    "It Must Have Been N": "Должно быть, это {1:nom}",
    "My Friend N": "Мой друг {1:nom}",
    "The Birth of N": "Рождение {1:gen}",
    "The Sun Sets on N": "Солнце заходит для {1:gen}",
    "We See N": "Перед нами {1:nom}",
    "N Ever Onward": "{1:nom,cap} - только вперёд",
    "N and Nothing More": "{1:nom,cap} и ничего более",
}
# a name alone, an adjective before a name ("[ADJ] [NO_ART_NAME]" is a name too), a name with a free phrase or an age:
# nothing of ours to add, or a part we cannot build
SKIP = {"N", "N N2", "The N", "N: [PHRASE]", "[PHRASE]", "N In [ANY_AGE]", "And [ANY_PRONOUN] Sang 'N!'"}

def shape(line):
    s = re.sub(r"\[(?:NO_ART_)?NAME\]", "N", line)
    s = s.replace("the [ADJ] [NOUN]", "the N2").replace("the [NOUN]", "the N2")
    s = s.replace("The [ADJ] [NOUN] and", "The N and").replace("The [NOUN] and", "The N and")
    s = s.replace("The [ADJ] N", "The N").replace("[ADJ] N", "N").replace("N [ADJ]", "N N2")
    return "The N and N2" if s == "The N and N" else s

rows, missing = [], []
for f in ("text_book_instruction.txt", "text_book_art.txt"):
    for line in open(SRC + f, encoding="cp437").read().split("\n"):
        line = line.strip()
        if not line or line.startswith("[") and line.endswith("]") and " " not in line or line.startswith("text_"):
            continue
        k = shape(line)
        if k in SKIP:
            continue
        if k not in RU:
            missing.append(k)
            continue
        # "N" also stands in words ("New", "Nuanced"): replace only standalone N / N2
        en = re.sub(r"(?<![A-Za-z])N2(?![A-Za-z])", "{2:name}", k)
        en = re.sub(r"(?<![A-Za-z{])N(?![A-Za-z])", "{1:name}", en)
        row = f"{en}\t{RU[k]}\tt"
        if row not in rows:
            rows.append(row)
# [PHRASE] (exe, next to the book title sets): [adverb] subject verb [ending]; the verb form follows the subject
ADV = {"Then": "затем", "Slowly": "медленно", "Suddenly": "внезапно", "Surely": "несомненно", "Only": "лишь"}
SUBJ = {"Time": "время", "The Day": "день", "The Fool": "глупец", "Nobody": "никто не", "Nothing": "ничто не", "It": "оно",
        "The Wise": "мудрецы", "The Dirt": "грязь", "The Sea": "море", "The Sands": "пески", "The Night": "ночь",
        "The Wind": "ветер", "The Future": "будущее", "The Past": "прошлое"}
VERB = {"Mourns": "скорбит", "Mourn": "скорбят", "Weeps": "плачет", "Weep": "плачут", "Can Say": "может сказать",
        "Knows": "знает", "Know": "знают", "Will Tell": "расскажет", "Foretells": "предсказывает", "Foretell": "предсказывают",
        "Laughs": "смеётся", "Laugh": "смеются"}
END = {"There": "там", "In The Beginning": "в начале", "In The End": "в конце", "Afterward": "потом"}
PRON = {"He": "он пел", "She": "она пела", "It": "оно пело", "They": "они пели", "We": "мы пели", "You": "вы пели", "I": "я пел"}
tables = [f"@{t}:{en}\t{ru}" for t, d in (("bk_adv", ADV), ("bk_subj", SUBJ), ("bk_verb", VERB), ("bk_end", END), ("bk_pron", PRON)) for en, ru in d.items()]
with open("data/m1/sb_books.tsv", "w", encoding="utf-8", newline="\n") as o:
    o.write("# generated by tools/gen_books.py: pieces of book title phrases; do not edit\n" + "\n".join(tables) + "\n")
phr = ["{2:@bk_subj} {3:@bk_verb}", "{1:@bk_adv} {2:@bk_subj} {3:@bk_verb}", "{2:@bk_subj} {3:@bk_verb} {4:@bk_end}", "{1:@bk_adv} {2:@bk_subj} {3:@bk_verb} {4:@bk_end}"]
def ru_phrase(en, cap):
    ids = [i for i in "1234" if f"{{{i}:" in en]
    return " ".join(f"{{{i}:cap}}" if cap and n == 0 else f"{{{i}}}" for n, i in enumerate(ids))
for en in phr:
    rows.append(f"{en}\t{ru_phrase(en, True)}\tt")
    # "[NAME]: [PHRASE]": the name keeps its own slot 5; after a colon the phrase goes on in lowercase
    rows.append(f"{{5:name}}: {en}\t{{5:nom,cap}}: {ru_phrase(en, False)}\tt")
# "[NAME]", "[ADJ] [NO_ART_NAME]": a bare name is a title only where the game puts a title (flag T)
rows.append("{1:name}	{1:nom,cap}	T")
# "And [ANY_PRONOUN] Sang '[NAME]!'"
rows.append("And {2:@bk_pron} Sang '{1:name}!'\tИ {2} «{1:nom,cap}!»\tt")

# a title the game wraps over two rows: the name row ("The Sheen Of Burials:") and the tail row ("Fact Or Fiction?")
# each come alone. Tails of one word ("Explained", "Questioned") are left out: they are words of the interface too.
# the name row only with its article: "{1:name}:" would take any label of two words ("Master Volume: 100%")
rows.append("The {1:name}:\t{1:nom,cap}:")
tails = []
for row in list(rows):
    en, ru = row.split("\t")[:2]
    m = re.fullmatch(r"\{1:name\}[:,]? ([^{}]+)", en)
    if m and " " in m[1] and ru.startswith("{1:nom,cap}") and "{" not in ru[11:]:
        tail = re.sub(r"^[:,]? *(- )?", "", ru[11:].strip())
        tails.append(f"{m[1]}\t{tail[:1].upper()}{tail[1:]}")  # any letter case: the dictionary ignores it
with open("data/m1/sb_book_tails.tsv", "w", encoding="utf-8", newline="\n") as o:
    o.write("# generated by tools/gen_books.py: book title tails alone (a wrapped title); do not edit\n" + "\n".join(tails) + "\n")
with open("data/patterns_books.tsv", "w", encoding="utf-8", newline="\n") as o:
    o.write("# generated by tools/gen_books.py from vanilla_text/objects/text_book_*.txt; do not edit\n")
    o.write("\n".join(rows) + "\n")
print(len(rows), "patterns; no Russian for:", missing)
