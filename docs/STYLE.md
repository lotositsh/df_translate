# Translation style guide

The translation is new work. Never consult or copy existing Russian translations of Dwarf Fortress.

## Voice
- Short, neutral interface Russian. Dry humour of the original is kept where it exists; nothing is added.
- Buttons and commands: infinitive (`Сохранить`, `Копать`, `Отмена`). Labels and headers: noun in the nominative.
- English Title Case becomes Russian sentence case: only the first word is capitalized (`Create New World` -> `Создать новый мир`). ALL CAPS stays ALL CAPS.
- Always write `ё` where it belongs.
- Address the player without `вы`/`ты` when a neutral phrasing exists; otherwise `вы`, lowercase.

## Width (hard rule)
- Every string has a budget in screen cells. Default budget = length of the English string. One character = one cell.
- `ru` must fit the budget. If the natural translation is longer: find a shorter synonym first, then abbreviate.
- Abbreviations must be readable and consistent: cut on a consonant and add a period (`макс.`, `мин.`, `кол-во`, `ур.`, `темп.`, `инф.`, `доп.`, `треб.`, `настр.`). Never drop a period, never cut to one letter, never mix two abbreviations of one word.
- When `ru` had to be abbreviated or noticeably compromised, put the natural full translation in `ru_full`. It is used later if the field proves to be wider.
- An abbreviation keeps at least four letters before the period unless it is a common one (`макс.`, `мин.`, `ур.`, `доп.`, `см.`, `шт.`, `ед.`, `вкл.`, `выкл.`). `Пис.` for `Писать` is not acceptable.
- Kept readable (batch audit, use these and no other cuts of the same words): неизв. неизвестный, безым. безымянный, тропич. тропический, историч. исторический, верт./гориз. вертикальный/горизонтальный, станд. стандартный, умолч. по умолчанию, подтв. подтвердить, приключ. приключение, легенд. легендарный, хирург. хирургический, осад. осадный, экон. экономика/экономический, цивилиз. цивилизация, др. другой, раст. растение/растительный, животн. животное, мн. ч. множественное число, сущ. существительное, прилаг. прилагательное, стр. страница, клав. клавиатура, предм. предмет, инстр. инструмент, снаряж. снаряжение, оруж. оружие, металл. металлический, камн. каменный, магм. магматический, климат. климатический, мифич. мифический, классич. классический, критич. критический, воен. военный, минер. минеральный, механич. механический, сравнит. сравнительный, лингв. лингвистический, природ. природный, солон. солоноватый, обыч. обычный, огранич. ограниченный, нейтр. нейтральный, реал. реальный, сложн. сложность, уменьш. уменьшить, загр. загрузка, обновл. обновить, обраб. обработка, обслуж. обслужить, откл. отключить, откр. открыть, тренир. тренировать, полир. полировать, удал. удаление, просм. просмотрено, взаимод. взаимодействие, дипл. дипломатия, этимол. этимология, глав. главный, элит. элитный, торг. торговый, насел. население, произв. производство, направл. направление, абсолют. абсолютный, абстр. абстрактный, безусл. безусловный, взволн. взволнованный, высад. высадка, графич. графический, дров. дровяной, дублир. дублировать, естеств. естественный, жидк. жидкость, кузн./кузнеч. кузнечный, мангр. мангровый, музык. музыкальный, мутн. мутный, ночн. ночной, подземн. подземный, портат. портативный, презир. презирает, принуд. принудительный, разр. разрешить, слаб. слабый, сжиг. сжигание, средн. средний, стекл. стеклянный, стрелк. стрелковый, травян. травяной, хронич. хронический, цепн. цепной, шёлк. шёлковый, экзот. экзотический, активн. активный, сохран. сохранить, коэфф. коэффициент.
- If no readable translation fits, do not force one: flag the row `wide`, leave `ru` empty and put the natural translation in `ru_full`. The string stays English in the game until the field is shown to be wider.
- Do not pad with spaces.

## What must be preserved exactly
- Leading and trailing spaces, the final punctuation mark (`:`, `.`, `!`, `?`, `...`), brackets and quotes.
- Tags in square brackets (`[C:7:0:0]`, `[B]`, `[P]`, `[R]`, `[KEY:...]`), numbers, `%`, `+`, `/`, key names.
- Symbols outside ASCII and Cyrillic are not available. Use `-` for a dash, `...` for an ellipsis, `«»` for quotes, `N` instead of the numero sign.

## What is not translated
- Flag `skip`, empty `ru`: strings a player never sees. Internal errors and debug text (`... is null`, `Missing ... definition`, file and token names, anything in `ALL_CAPS_WITH_UNDERSCORES`, C++/library messages).
- Flag `keep`, `ru` identical to `en`: text that must stay as is (key names, `FPS`, product names, single symbols, units such as `x`).
- Generated proper names (`docs/NAMING.md`).

## Grammar
- A string in this file is shown exactly as written, alone. Translate it as a complete label, not as a piece of a sentence.
- If a string only makes sense as a fragment of a longer sentence (it would need case, gender or number agreement with text you cannot see), do not guess: flag it `frag`, leave `ru` empty and say why in `note`. Those go to the grammar layer.
- Words that name a state of a creature or item with unknown gender: prefer a noun or an invariable form (`Без сознания`, `В ярости`) over a gendered adjective (`Раненый`).

## Recurring patterns (keep them identical across batches)
- Conversation choices: `State feelings of X` / `State minor feeling of X` -> `Выразить X` (accusative: `Выразить лёгкую досаду`); `Acknowledge lack of X` -> `Признать отсутствие X`; `Verbally struggle against X` -> `Словами бороться с X`. Not `Сказать о ...`, not `Заявить ...`.
- Compass letters in brackets are translated: N S E W -> С Ю В З (`(NSW)` -> `(СЮЗ)`, `(EW)` -> `(ВЗ)`).
- Minecart `Track` -> `рельсы`; `Upward`/`Downward Track` -> `рельсы вверх`/`рельсы вниз`.
- World generation parameters: `Minimum/Maximum Number of X` -> `Мин./Макс. число X`.

## Glossary
`docs/GLOSSARY.md` is binding. A deviation needs a reason in `note`.
