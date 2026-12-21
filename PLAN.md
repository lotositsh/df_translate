# PLAN: audit and finish the Russian translation (resume point)

Started 2026-11-20. Read this file first after a context compaction; then HISTORY.md (MISTAKES) and memory.
Do not re-read the old transcript. Code wins over this file: check `git log` against the ticks below.

## Working rules (these win over docs/BRIEF.md, docs/PROGRESS.md and older notes)
- Save the limit, weekly too. Stop when done or every remaining step is parked; finish and commit the current step first.
  No usage polling, no wake-ups or auto-resume. Before stopping: update this file, say where to resume.
- Fix the rule/generator/check, not rows. A generated file changes only through its generator.
- Measure before and after each fix with the corpus tools; commit each task with its tick and decision-log line.
- No translation batches through subagents; subagents only for wide read-only searches.
- Never launch the game. Steps that need it go to Parked and to LIVE_CHECK.md (Russian checklist for one user session).
  Exception: a live-check chat whose prompt carries the user's OK to launch it (user, 2026-11-21) drives the game
  itself with tools/game.ps1 and tools/drive.py (dev=1), reads screens as text dumps, collects evidence; it fixes nothing.
- Do not ask "continue?" after a step; ask parked questions in one message, in Russian, with examples.
- Wordings (revised by the user 2026-12-06): full Russian words, no abbreviations, slang or calques, never a cut ("…",
  "cut with a period"). Everyday rows: decide yourself and write the reason in the decision log. Terms seen across the
  game (stones, professions, races, positions) that are disputed: collect them and send the user one poll per session
  (the chert/merman/rope reed poll of 2026-12-04 settled what three rounds of guessing did not).
- No room for the Russian (P11, revised by the user 2026-12-06): English is the last resort, not the default. In order:
  (1) a shorter full wording or the field's free cells (lib.rs layer_room); a word may run up to a frame, a background
  change or the edge, before text one cell stays free (row_budget); (2) wrap over free rows below (W2, whole items);
  (3) for screens the player sees often, widen the field in the game's code (as X13, the embark tabs: the tab bounds
  and their click test together); (4) only then English, logged in budget.txt (capture mode) and fixed next session.
  check.py rejects an abbreviated word in data (tools/count_short.py measures).
- The Russian DF wiki and its editor's sheet are the default for terms (user, 2026-12-04), revised 2026-12-06: not
  against sense inside the game. Where a wiki term clashes on one screen (Millstone «Мельница» beside the mill), keep
  ours and write the exception and its reason in data/wiki/NOTES.txt. Disputes between the wiki and ours: the poll,
  then the players' dfint dictionary.
- Never stop while a task of the plan is open and doable (user, 2026-11-21: work until the 5-hour limit ends it).
  No stop at ~50% context: the context compacts by itself. So after every task: commit, and update the "resume here"
  entry in this file, so that a compaction or the limit cutting the chat loses nothing. Stop only when every task is
  done or waits for the game or the user. Then end with a ready resume prompt in a code block (English): read
  PLAN.md, resume from the latest "resume here" entry, the remaining order of tasks, the done-check; no rules in it
  (they live here); read only PLAN.md, the MISTAKES section of HISTORY.md and `git log -5`, nothing else.
- This file holds only what the next chat needs: working rules, the goal, open and [~] tasks, parked items,
  exceptions, the latest measures and the latest "resume here" entry. A task ticked [x], an older measure or
  audit, and an older decision-log entry move to DONE.md (append, newest first) in the same commit. Nothing is
  deleted. DONE.md is read only when a task needs its history.
- Evidence before a fix. A bug seen only in the game is first reproduced here: a test built from a report/trace
  (L14) that fails, then the fix, then the test passes. No evidence -> no code change: add the evidence step to
  LIVE_CHECK.md. A guessed cause never goes into a commit as a fix (L13 and HISTORY MISTAKES: blind fixes missed).
- One game session collects evidence for every open live bug at once: before it, LIVE_CHECK.md lists per bug the
  screen, where to point, what to press (report key, trace). No back-and-forth one bug at a time.
- A live bug is ticked [x] only after a live check saw it fixed in the game: the user's session or a live-check
  chat (user, 2026-11-21: Claude checks in the game itself), with the report or dump named. Until then [~] "fixed
  offline, live unverified", and the chat's report says so.

## Goal (definition of done)
1. `sh tools/ui_sweep.sh` + `python -I tools/sweep_classes.py`: classes `label` and `sentence` near 0;
   `noise` (binary garbage) and `debug` (errorlog / FMOD / crash messages, never on screen) are the listed exceptions;
   `fragment` is covered by the generated corpora below.
2. `python -I tools/corpus_sweep.py`: MISS 0 and LATIN 0 on the generated corpora (exceptions listed below).
3. `python -I tools/sweep_all.py`: gamelog, legends, raws_desc 100% or every miss listed as an exception.
4. `sh tools/cargo.sh test --release` (in hook/) passes; `sh tools/build_dist.sh` last line is OK.
5. `sh tools/check_generated.sh`: every generator reproduces its data file (no hand rows in generated files).

## Measurement tools (added in this audit)
- `tools/sweep_classes.py`: splits ui_sweep MISS into noise / debug / fragment / sentence / label.
- `tools/corpus_sweep.py`: one probe over work/ corpora (artform_sents, beast_sents, item_sents, legends_in,
  combat_in, golden_en, bk_in, g_in, g_items_in, appearance_strings, book_strings, mythical_probe, sites_probe,
  legends_capture4): MISS and LATIN (English words left inside a translation) per corpus.

## Live session 2026-11-21 (first game run of HEAD; capture in work/live1_capture.txt, widths in work/live1_budget.txt)
The build crashed at start (T1 audit fix, hooks on one page): fixed in ed901f2 before the session. The capture is the
ground truth: the samplers built forms the game never draws, so U6/U9 corpora said 0 while the screen was English.
All 153 captured lines MISS on HEAD; corpus live1_capture in corpus_sweep. Classes (each fixed by rule, then measured):
- [ ] L8 Name the game abbreviated itself: "Stray Water Buffal Bll, (Tm)" (the exe drops vowels to fit; hook before it).
      2026-11-21: exception until evidence. No static trace of the abbreviating function: no vowel string
      ("aeiou"), no a/e/i/o/u bit mask (32/64-bit, with y) and no 'c-a <= 20' range check in the exe. Evidence step
      in LIVE_CHECK.md: Ctrl+F10 on a list row the game shortened; trace.txt gives the draw call's callers, from
      which the function is found and hooked before it drops vowels (no code change without that report).
- [ ] L10 Embark tabs "Dwarves / Items / Animals" and cut rows "cave blob leather sibrek ... 10 оч." are not in the
      capture: drawn by a path the hook does not see (find the exe function).
      2026-11-21: the words translate offline (Дварфы / Вещи / Звери; «мешки сибрека из кожи пещерного волдырника»),
      so the drawing path is what the hook misses. Evidence step in LIVE_CHECK.md (Ctrl+F10 on the embark tabs and on
      a cut item row).
- [~] L11 Job cancel live forms (U3 corpus 0, screen wrong): "неогранённые самоцветы из самоцвета", "Загон/пастбище:
      Бродя. недоступно." (cut).
      Done 2026-11-21: the screen text is exactly our translation of "Needs gem rough gems." (job item of the gem
      class + the item noun): engine rule (text.rs parse_np) drops a material that repeats the head noun -> «Нужно:
      неогранённые самоцветы.»; golden cases. «Бродя.» is the hook's cut, not the translation (the full row
      translates: «Загон/пастбище: Бродячая собака (ручная)»: Животное недоступно.»): L13/P9 class, evidence step
      in LIVE_CHECK.md. Live unverified.
- [~] L13 Abbreviations in the tile hover box ("Торговый п.", "илистая г.", "пол пещ.", "Шахт."), though the box is
      wide. Not the dictionary ("Trade Depot" -> «Торговый пост»): the hook's "cut with a period" rule (lib.rs display:
      a translation longer than the English stops before the next text start on its row). STARTS mixed every layer, so
      a text of the map under the hover box counted as the next text. Fixed 2026-11-21: STARTS keyed by layer cells,
      the cut sees its own layer only. Live check: NO effect (still «Торговый п.», «илистая г.», «грибница из толст.»:
      each cut exactly at the English length, so some start lies right after the English end on the same layer, or a
      previous-frame start of the moving box). It was a blind fix: next step is a trace (dev=1, cmd.txt `trace 200` with
      the cursor on a trade depot) to see which start triggers the cut, then fix that path. Left: the cut
      itself still writes an abbreviation where a real column follows; by the user's rule (no abbreviations) it needs
      a shorter full-word wording or a wider field (P9 with live*_budget.txt).
      Evidence 2026-11-21 (Ctrl+F10, report_1795225558): the hook drew «Торговый пост» and «грибница из
      толстошлемника» whole (next-start None); then the joiner took the one-piece hover rows for wrapped text
      (flush 2 pieces [Trade Depot silty clay]), every row translated alone, and draw_para/by_rows cut each to its
      English width («Торговый п.» 11, «илистая г.» 10, «грибница из толст.» 18). Fixed: by_rows grows a row into
      the free cells of its own layer (row_budget = the capture's budget rule; taken() now per layer), cuts only
      without room. Test row_budget_hover_box. Live unverified (needs the build installed with the game closed).
- [~] L15 Legends epoch page (report_1795225893): "In 94, The [Third ]Persecution of <religion> in <site> occurred.",
      "<S> of <E> persecuted <religion> in <site>. Several people were expelled[ and some sacred sites were
      desecrated]. / Dozens of people were expelled. / the human X was expelled.", "<group> were hired as scouts by the
      attackers." (after the attack sentences), "The Fourth Pillaging of X occurred." (ordinal words). Rules in
      work/gen_legends.py from the exe pieces (pe.py xref " persecuted ", " were hired as scouts by ").
      Done 2026-11-21 (gen_legends.py L15 block): the sentence of 0xb934b0 (person of an entity, agreement), the
      follow-up clauses of 0xb9362b as rows without a period (tr slots of the joined sentence: " and ", ", and "),
      a person expelled [with N others] + clauses; collection names of 0xbdd660 (Pillaging, Conquest, Destruction,
      Surrender, Persecution) with ordinal words First..Tenth, as names (flag t) and "<name> occurred."; scouts in
      H7. check_shadow also reports unit-first rows over "The {..." rows: 37 ann rows ("{1:unit} was beheaded.")
      moved to patterns_last (the agreeing legends rows win). Golden cases. Live unverified (LIVE_CHECK §5).
- [~] L16 Codex list right column (report_1795225843, U5): the game cuts "<Material>-bound Codex" itself to the
      column ("Bloodstone-bound...", "Almandine-bound ...") before the hook sees it, and the Russian «Кодекс в
      переплёте из <материала>» is wider than the column (runs past the frame). Needs: the cut English form read as
      its title (the translator's recent-keys rule for cut titles, or the material from the prefix) and a wording
      that fits the measured column (budget of that field), e.g. «Кодекс: рубин» style; ask the user if unsure.
      Evidence 2026-11-21 (work/reports/report_1795250924, live4): the column starts at x=157 and holds 19 cells
      (the game cuts English to 16 + "..."); «Кодекс в переплёте из изумруда» is 30, «... грифельного сланца» 40.
      Done 2026-11-21 (22212db): text.rs bound_codex: Title Case "<material>-bound Codex", whole or cut at/after the
      hyphen, -> short «Кодекс: риолит» (fits 19) + full «Кодекс в переплёте из риолита» (where the budget allows);
      test bound_codex_column. live4 MISS 47 -> 21. Left: a cut inside the material ("Yellow Spessarti...",
      "Precious Fire Op...": material ambiguous, English stays; LIVE_CHECK §5). Live unverified.
- [~] L14 (first, before L4-L13) Bug report key, no dev=1 needed: the user presses it when a row looks wrong; the hook
      writes dfrus/report_<time>/ with the screen text (dump), sprite layers (layers), and a trace of the next frames
      (each drawn string: source text, position, layer, which row/rule translated it, cut or grown and why, the
      field width). The user sends the folder instead of a screenshot; the chat turns it into a failing test. Reuse
      the dev harness (dump_screen, dump_layers, TRACE in lib.rs). Check the chord is free in the game's keybindings
      and in DFHack (Ctrl+F9 is the toggle). Add it to README and LIVE_CHECK.md. Then L13 uses it.
      Done offline 2026-11-21: Ctrl+F10 (free: interface.txt binds F11 and F1-F8 only, DFHack inits no F keys) ->
      dfrus/report_<unix secs>/ screen.txt (main layer), top.txt (top layer: hover boxes), layers.txt, trace.txt (3
      frames: every draw call with layer, callers; "-> short/full/cut at x [drawn] en ru full budget next-start(x,
      frame) rule d1 pattern #N / dict [key]"; boxes with their rule). Translator.why records matched rows (test
      why_names_the_rows). README section. Live unverified: the user presses it once in LIVE_CHECK.

      L4/L5/L7 done 2026-11-21 (443f371 + next commit): item state prefixes, containers, seeds (l043_seeds), unit
      statuses, number labels, midwinter dates, vanilla mod names «Основа: ...», "Unusable X", Up/Down Stairway (bare
      phrase lowercases words after '/'). Corpus item_states 1227 -> 0. Left in the captures: help pieces (L9, the
      capture logs a piece before the joiner joins it: evidence via Ctrl+F10 only), credits/save names/key letters
      (exceptions), L6, L8, markup thought "She was interested remembering  a fine Trade Depot." (double space).

## Live check 5 (2026-11-21, HEAD 11af4f6 installed 15:17; chat drove the game, dev=1)
Route: main menu and mode paragraphs, new world (default, 100 years, region6 «Циклопические вселенные», kept),
legends tour 3 entries per category (work/live5_legends_tour.txt), embark -> «Тщательно готовиться к пути» (all
tabs, all 15 item categories). Not done: fortress play (LIVE_CHECK §4), scrolling lists to the end (no wheel command).
Files: work/live5_capture.txt (65 rows), work/live5_budget.txt (35 P11 rows), reports work/reports/live5_<screen>_<id>.
Seen fixed: L9 (ticked [x], entry in DONE.md).
Order of work: V1, V2, V3, V4, V6, V5, V7-V9; V10 with L10/H9; V11-V12 by decision.
- [~] V1 Embark item list (Вещи, right column; report prep_items_wood, prep_items_leather): (a) the name field
      (x 119-139, 21 cells) has no room check: «брёвна из гоблошляпника» (23) is drawn "short ... budget0" and the
      price at x 140 overwrites it: «брёвна из гоблошляпни3 очки», «блоки из каменной сол5 очки», «грибница из
      толстошлемн1 очки», «болты из висмутовой бро6 очки», garbage «брёвна из древесины а3 ptsо»; «кожа седого
      сурка 5 очков» shifts the price column. (b) price agreement: the number is a separate draw ([3], "no row"),
      the piece " pts" alone becomes « очки» (pattern #51030), so «5 очки», «3 очки», «1 очки»; joined runs are right
      («10 очков»). Left list: «100 очков» touches the «+» icon (pshot work/live5_prep_items.png).
      Done 2026-11-21: (a) the trace shows each layer's cells pointer flip per frame (L93350/Lea9b0: double
      buffer), so STARTS keyed by it never saw the price of the frame before: keyed by layer slot now
      (lib.rs first_start, test price_column_from_the_frame_before); room runs up to the next start minus one
      cell, not the English width (room_to_start); a name that still does not fit takes a shorter full wording
      (text.rs compact: «брёвна гоблошляпника», «брёвна дуриана», «серебряные шары»: of two leading adjectives
      the raws' quality word goes), then English + P11. A bare number one cell after a name from other code is a
      column, not running text (column_number: «кожа седого сурка 5 очков» shifted the price). (b) a piece
      " pts" drawn after a number is translated with it (number_before + lookup_after: «3 очка»). Terms: ball
      -> шар (raws: only the trap part), spiked -> шипованный (dfwk). Measure: live5 item names wider than the
      20-cell column 12 of 27 -> 0; corpus_sweep 486 / 43 unchanged. Left: «100 очков» touching the «+» icon
      has no trace (LIVE_CHECK). Live unverified.
- [~] V2 Legends event sentences left English (no row; reports legends_entity_events, legends_hf_page_kind_kills,
      legends_slab_text): "began accepting bribes in exchange for leniency as the captain of the guard of",
      "began embezzling funds as the bookkeeper of", "breached the Underworld at", "the bodies of ... were added to a
      gruesome sculpture by", "were impaled on bismuth bronze pikes by", "the body of ... was impaled on a ... spear
      by"; HF page "He was one of the only ones of his kind." / "It was ... of its kind." (the "one of the first"
      variant translates); slab "The slab reads "I am <name>, once of the Underworld. By <name>, Привязываю себя к
      месту."" (only the tail translates); roads «завершение строительства The Gleeful Ways connecting Blockadeashes
      and Merchantguilds», "The Bridge of Amusement as a part of The Gleeful Ways"; theft «87 г. a raw pond turtle, :
      похищено из ...» and a cut English HF name «гоблин Tode Sinfulfo» (capture). Trace: the piece "In" becomes «Ин»
      (a transliteration slot takes the English word "In").
      Done 2026-11-21: (1) the game puts two spaces between sentences: the slab row (one space) never matched and the
      split left it half English; text.rs reads a multi-sentence text with one space first (kept when no sentence
      stays English). (2) gen_legends.py V2 block from the exe pieces: crimes of an office holder (0x1643e50) «начал
      растрачивать средства, будучи счетоводом в ...», breach of the Underworld (0x1700d90), bodies of the defeated
      (0x1702620: impaled on X, gruesome sculpture, grotesque pillar, grisly mound, hung, mutilated, flayed, animated)
      with person lists «дварф A, дварф B и дварф C», roads «завершение строительства «X» в составе «Y» между A и
      B» (0x16fdbd8 connecting, as a part of); dict: "one of the only ones of his/her/its kind". (3) names.rs: a
      two-letter English function word ("In", "On") is no name («Ин»). corpus_sweep live5_capture (new corpus) MISS
      63 -> 54, total 549 -> 540 (LATIN +1: a capture name with its accented letter lost, exception). Left without
      evidence: theft «a raw pond turtle, :» and the cut HF name "Tode Sinfulfolded after defeating ..." (LIVE_CHECK
      §5). Live unverified.
- [~] V3 HF slot with a title or an unnamed kind fails, so the sentence falls back (reports legends_hf_title_slayer,
      legends_hf_slot_kinds): "the dwarf dark slayer Rimtar Gangink" (whole sentence English, and «во главе
      защитников - the dwarf dark slayer ...»), «выдав себя за «the elf the monster slayer Mafi Rockgood of The
      Maroon Bird»» / "the elf the scholar ...", «the lumbering horror One Deathdusts: вражда с ...», «the mate of the
      lumbering horror Efami Romanceleap: ...».
      Done 2026-11-21: the kinds are Lua-made (creatures.lua night trolls: flavor words of night_troll_flavor /
      strength / agile, end phrases " of the night", " of evil", spouse castes "mate of the <adj> <name>"; secret.lua:
      a necromancer's raised dead "<adj> <noun>" ("dark slayer"), ghosts, ghouls): work/gen_night.py makes them
      (l040 225 -> 911 rows; also its accusative rule: = genitive only in the masculine singular and the plural,
      «тёмную каргу»). text.rs: "X of the Y" is X + Y in the genitive («пара грузного ужаса»); a race after a person
      named with an adjective joins its last word («тёмный убийца-дварф»). names.rs: a first name that splits into
      English words before a surname gloss is a name («Римтар Чернила Шайки»). Lexicon: monster slayer «истребитель
      чудовищ» (identity, exe 0x165d6e0). Goldens 248/251 corrected: by creatures.lua the caste "consort of the dusk
      creature" is the person's own, so the name stays in its case («супруг сумеречного существа Содел»); 8 new
      golden cases (V2/V3). corpus live5_capture MISS 54 -> 51 (LATIN +2: wrapped capture rows "... by The" now
      translate up to the cut), total 540 -> 537. Left: «эльф ... обманула» gender (V12). Live unverified.
- [~] V4 P11 misses with no full wording yet (budget P11 rows, live5_budget.txt): legends right column 20 cells
      (reports legends_artifact_type_column, legends_codex_column): "Dwarf Bone Buckler" (ru 22), "Bismuth Bronze
      Bow" 24, "Iron War Hammer" 21, "Iron Chain Leggings" 23, "Silver Short Sword" 23, "Hornblende Slab" 24, "Lay
      Pewter Slab" 30, "Lavender Jade Slab" 25, codex cuts "Claro Opal-bound..." «Кодекс: кларовый опал» 21,
      "Clear Diamond-bo..." 24, "Pink Garnet-boun..." 22 (L16 sibling: the column is 20 here, not 19+); buttons
      "Confirm" room 8 (aquifer warning before embark, report embark_confirm_button), "Off" room 3 (Враги: Off,
      report embark_difficulty_off_hard; Hard stays by exception).
      Done 2026-11-21 (decision by rule): the legends lists leave two blank rows between items, so a text with no
      room on its row takes whole words over up to 3 rows below when they are free (lib.rs display: blank, no
      text start this or the frame before, layer_room; wrap_rows, test wrap_rows_into_blank_rows): «Железный
      боевой / молот», «Кодекс: кларовый / опал». A shorter full wording first (V1 compact: «Баклер кости
      дварфа»). Confirm: short «Принять» (8 cells), full «Подтвердить»; Off: «Нет» / full «Выключено» («Выкл»
      was an abbreviation), On: «Да» / «Включено». live5 P11 rows of V4: 17 of 17 get a wording; the other 18 of 35
      are V5 (breadcrumbs, 15 cells), V6 (cut titles) and V1 (pts). Live unverified.
- [~] V5 Breadcrumb tabs, 12 cells + "..." (report legends_breadcrumbs): English when the Russian is longer
      (P11): "Historical f...", "Ertal Zirilo...", "Oson Smaspes...", "Underground ...", "Unnamed unde...", "Chronicles
      b..."; and a game-cut name transliterated cut: "Atheli Ileth..." -> «Атели Илет...», «Цивилизация...». Needs a
      crumb wording rule (short form of the category, the name's first word).
      Done 2026-11-21: a name seen on its page comes back as short = the part before its first ", " or its first
      whole words + "..." in the cells the game gave the English (text.rs crumb, test crumb_words: «Эртал...»,
      «Атсернунур...») and full = the whole line where the field has room; "X" and "X:" keys are one title; dict short
      forms for the trail: Historical figures «Личности», Chronicles by age «Хроники», Unnamed underground area
      «Подземелье» (full forms kept, shown where the budget has room). live5 P11 rows of 15 cells: 13 of 14 get a
      wording; left "Underground ..." (needs the clicked key in recent; offline it glosses «Нижнее измельчение»).
      Live unverified.
      2026-11-22 again (live check 6: trail tabs still ended in "..."): crumb gives the name part or its first whole
      words with no cut mark («Эртал», «Арани»); tests crumb_words, cut_line_seen_before. Live unverified.
- [~] V6 Game-cut English titles translated as words, meaning lost (reports legends_artifact_type_column,
      legends_codex_column, prep_items_leather): "Honey Yellow Ber..." -> «Жёлтый мёд...» (beryl), "Giant Raven
      Parc..." -> «Гигантский ворон...» (parchment), "Forgotten Beast ..." -> «Забытый зверь ...», candidates
      "Bat Parchment Sc..." «Летучая мышь Пергамент...», "mountain goat lea..." «леа из горного козла...». Embark cut
      names stay English: "giant cave spider s...", "bitter orange woo...", "saguaro rib wood ...", training weapons
      "nether-cap traini...", "pomegranate wood ...", trap parts "giant iron axe bl...", "large, serrated c...",
      "enormous copper c..." (reports prep_items_training, prep_items_trapparts). Rule: a cut last word is never
      glossed; the full title comes from the recent keys or the column takes a full wording that fits.
      Done 2026-11-21: text.rs cut_title (the old cut block as a method) runs first for a text cut inside a word
      (cut_in_word: the fragment is no lexicon or English word), so no pattern transliterates the fragment («леа»,
      «воо», «бл»); complete_cut fills the word from the one lexicon noun that continues it (plural merged:
      "Honey Yellow Ber..." -> «Гелиодор...») or the one word that makes a noun phrase the parser reads ("Giant Raven
      Parc..." -> «Пергамент гигантского ворона...»); with two readings (leather / lead) a thing's name stays
      English, a person's or place's name keeps its whole words («Ометху...»). corpus total 537 -> 535; 5 golden
      cases. Left: ambiguous embark cuts stay English ("giant cave spider s...", trap parts): the game drops the
      word before the hook sees it. Live unverified.
- [~] V7 Death year marker: HF list column "d. 2" (English abbreviation; report legends_hf_death_column) and HF page
      «Олнго ..., гоблин, ум. 2» (Russian abbreviation with a period). Full wording, e.g. «умер в 2 г.» / «† 2».
      Done 2026-11-21 (decision: gender-free full words, the line does not give the figure's sex in every row):
      «год смерти: 2», «год рождения: 19», «годы жизни: 19-33» in data/patterns.tsv (18 rows) and gen_legends.py;
      the list draws "d. " and "2" apart: an abbreviation piece now opens running text (lib.rs abbrev_piece, test
      abbreviation_piece_goes_on), so "d. 2" translates whole and takes the column's free cells (else English +
      P11). Live unverified.
- [~] V8 HF page kill counts (report legends_hf_page_kind_kills): «Гоблины () в «Верховном падении»: 5» (empty
      parentheses), «Манеры () ...» (wrong noun, check the English source in the trace/raws).
      Done 2026-11-21: the box was filled before the trace began, so its English is not in the report; the rows
      "{n} {kind} () in {site}" translate right offline. Rule: Russian output keeps no empty "()" (text.rs
      drop_empty_parens after every pattern, test no_empty_parentheses). «Манеры» is right: the cave creature
      MANERA (creature_next_underground.txt), not "manners". Live unverified.
- [x] V9 Animals tab (report prep_animals): "Hunting dog, " and "War dog, " have no row (pattern #17214 {1}, covers
      «Самцы яка, », «Собаки, »).
      Done 2026-11-21: the row "{1:np}, " (patterns_gen) needs the noun: hunting dog «охотничья собака», war dog
      «боевая собака» (l041_misc, all cases). Live unverified.
- [ ] V10 Embark tabs still English, not in trace or screen dump (report prep_tabs, pshot work/live5_prep_dwarves.png):
      "Dwarves / Items / Animals" and the skill tabs "Crucial / Labor / Combat / Other": evidence for L10/H9 (draw path
      the hook does not see).
      Evidence 2026-11-21 (static, tools/pe.py with the venv): no tab word in screen/top/layers/trace of the
      report. "Dwarves" (rva 0x1645e98) and "Crucial" (0x1769640) are used in the embark function 0x1071450 (the one
      whose addst calls the traces show). At 0x107466a it calls 0x735c0(flags, 0) (a bit test); set: the label is
      drawn glyph by glyph by 0xaf4810 with a texture from a font table ([r12 + char*4 + 0x4e0 / 0x8e0], signed
      char index: a Cyrillic byte would read before the table); clear: ADDST 0xaf3400 (hooked) draws it. So the hook
      never sees these labels while that flag is on. Fix candidate (not made, V10 rule: no code without the live
      cause): detour 0x735c0 for the one return address 0x107466f (and the tab loops of the same function) to take
      the ADDST branch while Russian is on, so the labels draw as text and translate. Live step in LIVE_CHECK §3.
- [x] V11 Decide: exception or wording. Main menu "Copyright (C) 2002-2026 by Tarn Adams, Bay 12 Games" (report
      mainmenu_copyright; names stay Latin by P4, "Copyright ... by" is English); "4 x 4" embark size (Latin x);
      «Экспорт XML».
      Decided 2026-11-21: copyright «Авторские права (C) 2002-2026: Tarn Adams, Bay 12 Games» (prose Russian, names
      Latin by P4; the row was "keep"); sizes "N x N": the 5 "keep" rows removed, the pattern gives «4 х 4»
      (Cyrillic «х» is the usual Russian size notation; the font has no «×»); «Экспорт XML»: exception (a file
      format name, like key names). Live unverified.
- [~] V12 Russian grammar seen (not in the error definition; check by rule): gender of the role «дварф Зан ... стал
      королевой», «эльф Элета ... стал королевой»; label agreement «Температура: Жаркий», «Прочая флора: Густой»; hint
      «Нажмите «Высадка»» while the button reads «В путь»; name gloss "Speckledlead" -> «Крапчатое Предводительство»
      (lead is the metal); candidate «Оттирание поэта бороздчатый...» ("Poetscrubbed the Grooved T...").
      Done 2026-11-21: (1) role gender: agreement slot "{1+3?...}" (text.rs: slot 1, feminine when slot 3 is): a
      masculine race noun with a feminine title is a woman («дварф Зан ... стала королевой»); gen_legends ev() /
      events() pass hint p for "became the/a {p} of/in" (12 rows); golden 250 corrected. (2) world-map panel values
      after a label are predicatives, no agreement: Hot «Жарко», Warm «Тепло» («Тёпл» was a cut word), Temperate
      «Умеренно», Cold «Холодно», Freezing «Морозно», Scorching «Знойно», Dense/Thick «Густо». (3) hint «Нажмите «В
      путь»» (the button's word). (4) "Speckledlead": DF's language files have no metal "lead", only LEADER with
      the verb "lead", so «Предводительство» follows the source: kept. (5) a cut inside an epithet drops the epithet
      whole («Оттирание поэта...»). corpus total 527 -> 524. Live unverified.
- [~] V13 Tools: drive.py and legends_tour.py assume a 2560x1440 client; this window was 1200x800, then 1320x812, and
      click/hover take window pixels (legends_tour's back arrow "click 36 110" misses). Read the client size
      (game.ps1 pshot prints it) instead of the constant. Popups live on the top layer: `dump` does not show them.
      Done 2026-11-21: drive.py reads the client size from the window (client_size, ctypes GetClientRect) for every
      click; click_ref scales pixels read off a 2560x1440 screenshot (legends_tour's back arrow); dev command
      `dumptop <file>` (lib.rs) and drive step `top` print the top layer (popups, hover boxes). Unverified until a
      live-check chat runs the tools.

## Live check 6 part 1 (2026-11-22, HEAD 9d79f15 installed 19:46; chat drove the game, dev=1)
Route done: embark on region6 (site in «Заточённая пустыня», prepare carefully), fortress menus and toolbar hints,
tile hover, 3 dwarf sheets, world screen partly. Files: work/live6_capture.txt, work/live6_budget.txt (P11 rows),
reports work/reports/live6_<screen>_<id>. Screenshots come back black (PrintWindow): text dumps only.
Seen fixed: V1 (prep_items_leather: prices in one column and agreeing «5 очков», «1 очко», «3 очка»; wood names
whole), V9 («Охотничья собака,», «Боевая собака,», prep_animals_points), V11 (copyright Russian on the main menu,
«4 х 4» on embark), V12 part (hint «Нажмите «В путь»», panel «Жарко», «Знойно», «Скудно»), V4 part («Принять»,
«Враги: Нет»), H6 toolbar part (every toolbar hint Russian, «Задать маршруты вагонеток.»). Not seen: V2-V8, V10,
V12 role gender, H1-H5, L11, L13 (the route did not reach them).
Classes (most visible first):
- [~] W1 Pieces of one row placed by the game at English widths (label + value, mineral list, hint with a key, label
      + number, header labels): with the V1 next-start rule the longer Russian gets no room -> English ("Trees: "
      before "None", "Iron" "Gold" "Silver", "To recenter, press " before "wasd", "Points Left: " before "384"), or,
      on the frames where it is drawn, the next piece overwrites it («Чтобы вернутьwasd», «РастенияИное» in the
      fortress header). Reports embark_map_panel, embark_recenter_hint, embark_hint_overlap, prep_animals_points,
      fort_header_stocks. Rule needed: lay out the whole row (join the pieces as one text) instead of each piece alone.
      Done 2026-11-22 (fixed offline, live unverified): the traces show the game draws the next piece at the cursor
      where the translation ended («Прочая флора: » 144..158, "None" at 158), so the start that blocked the label was
      its own follower. lib.rs limiting_start: a start of the frame before at the cursor where this piece ended (+1)
      moves with the translation, no neighbour; a start that stayed at the English end after a translation was drawn
      is a fixed column (V1 price) and the place keeps the English (FIXED). Centered labels get the same room check
      (centered_fits): «Растения» touched «Иное» in the 7-cell stocks header; "Plant" there is «Плоды». Tests
      follower_at_the_cursor_is_no_neighbour, centered_label_keeps_its_gap.
- [~] W2 The V4 wrap fires for a piece that has more pieces after it on its row: «Чтобы вернуть / центр, нажмите»
      with "wasd" left on the first row, «Осталось / очков:» with "384" between (embark_hint_wrapped,
      prep_animals_points). Wrap only a whole list item (no text start after it on its row).
      Done 2026-11-22 (live unverified): wraps_alone (no start after the piece on its row, either frame); test
      wrap_only_a_whole_item.
- [~] W3 Abbreviations and cut words in data: «Мастерск.» (Workshops: places tab, build menu, labor tab), «Проф» (the
      "Prof" column, a cut word with no period: count_short misses it), «ч. II» (music "Part II") (fort_places_tabs,
      fort_citizens_list, fort_game_menu_music). count_short must also catch cut words without a period.
      Done 2026-11-22: count_short.abbreviated also catches a long word cut with a period ending a short label
      («Мастерск.»), a period before a number («ч. II») and a cut with no period (one-word label, up to 6 letters,
      only the start of a word of the full form, in no other row of data; short adjectives are words): data 0 -> 44
      found -> 0. work/p11_full_forms.py rewrote them (33 to their full forms, 11 HAND: «Мастерские», «Испанская
      сюита, часть II», «Астрономия»...). "Prof" (5-cell column) «Дело», full «Профессия». check.py fails on HEAD data.
- [~] W4 Stone economic use lists: "Make steel bars, Make pig iron bars, Make quicklime" -> «Изготовить известь «steel
      bars, Make pig iron bars, Make»» (the catch-all "Make {1} {2}" reads the list); "Ore of tin, Glaze clay/stone
      craft, ..." cut list English (fort_stone_uses).
      Done 2026-11-22 (live unverified): text.rs capital_list, before the patterns and the cut-in-word check: a whole
      line of sentence-case items, each translating alone (no sentence, no Title Case title or name), joined by ", ";
      a game-cut last item -> ", ...". 3 golden cases; 888 list-shaped corpus lines unchanged against HEAD; corpus
      524 / 48. A long list may find no room in its field: then the English stays (P11).
- [~] W5 Unit sheet tabs with no room (P11): "Rooms" 5 cells («Комнаты» 7), "Social" 6 cells («Общение» 7)
      (unit_overview, unit_skills_tabs): full wordings that fit.
      Done 2026-11-22 with W16 (live unverified): short forms that fit, the long one as ru_full where room is
      measured: Rooms «Жильё»/«Комнаты», Social «Связи»/«Общение». Test measured_fields_have_a_fitting_wording.
- [~] W6 World screen site label English: "The Dark Goblin Pits Of Closedwicked" (hover on the world screen, dump row 5;
      no report yet: take one). Class: site type names "The <adj> <race> <kind> Of <name>".
      Done 2026-11-22 (live unverified): gen_patterns.py rows "The Dark {race} {Fortress|Pits} Of {name}" and the
      raceless "The {type} Of {name}" (+ "Mysterious Lair" «Таинственное логово»), Title Case only. live6b site names
      0 -> 14 of 14; 5 golden cases; corpus_sweep 524 / 48 unchanged.
- [~] W7 Embark items: "giant iron axe blades" -> «лезвия топора железа гиганта» ("giant" read as a creature, then
      compact drops «из»); "large, serrated iron discs" no row (comma inside the name) and its " pts" English
      (prep_items_trapparts).
      Done 2026-11-22 (live unverified): the raws ADJECTIVE goes before the material; lexicon line `i <adjective>
      <Russian> <item noun>` (9 rows from item_*.txt: giant axe blade, large serrated disc, large pot/dagger, short/long
      skirt...) makes it the thing's adjective, only before its own item ("giant bone bolts" stays the giant's bone);
      "<adjective>, " is one noun phrase (pure adjectives only: "limestone, gold" stays a list); a plant part is the
      whole head ("axe blade" is no grass blade: «из капока»). sample_items.py writes the ADJECTIVE shapes (item_names
      10198 -> 10226, MISS 0). Corpus diff against HEAD: 57 lines, all these names; 5 golden cases.
- [~] W8 Prepare-carefully confirm row: "384 points remain!", "70 unpicked skills!" English (prep_confirm_remain).
      Done 2026-11-22 (live unverified): patterns.tsv rows from the exe pieces " points remain!" / " unpicked skill"
      (+ "s!"), the noun agreeing with the count («Осталось 384 очка!», «Не выбрано 70 навыков!»); 3 golden cases.
- [ ] W9 Game-cut names stay English: embark "voracious cave crawler le...", "round lime wood training ..."
      (prep_items_leather, prep_items_training); tasks "Shorast Gikenfath, expediti..." (fort_tasks_cutname).
      2026-11-22: known issue, no change. The cut word has several completions ("le..." = leather, leaf, leg...) and
      the screen draws no whole name to take it from; whole words + "..." would name another thing (the creature
      instead of its leather). Needs the item's full name from the game (a hook on the list's source), not a guess.
- [~] W10 Wordings: justice tabs «Висяки» (slang) and «Интеллект» (Intelligence = разведка); Windmill and Millstone
      both «Мельница» (fort_justice_tabs, fort_build_machines).
      Done 2026-11-22: check.py errors on slang (SLANG list) and on one Russian label for an English word and its
      compound with a lexicon noun ("Mill"/"Millstone"); both failed first. Millstone «Жернов», Cold cases
      «Нераскрытые» (13 cells, beside «Открытые»/«Закрытые»), Intelligence «Разведка».
- [~] W11 Personality sentence with no row: "He only rarely tries to assert himself in conversation."
      (unit_personality; work/live6_capture.txt).
      Done 2026-11-22 (live unverified): exe pieces "only rarely tries to assert " + pronoun + " in conversation" (the
      game joins the reflexive with the other facet's tail): trait rows in data/traits/t004.tsv, gen_traits; golden.
- Evidence: L8/H8 "Stray Water Buffalo Cw,  (Tm)" drawn by 0x143cdc8, callers 0x142dc38 / 0x142ea4c
  (fort_pets_abbrevname). H9: the wagon window draws no item names as text, only "(сливовая древесина)" rows
  (fort_wagon_items).
Driving notes: keys and clicks act after 2-4 s (wait w=3+); `hover` holds the pointer and blocks the user's own
clicks: always send `hover off`, never run a hover sweep in the background; Esc on the main view opens the game menu.

## Live check 6 part 2 (2026-11-22, same build; new fortress «Эстилфеб» on region6, Играть; chat drove the game, dev=1)
Route done: embark (Играть), world screen (site hover over the map, tabs Цивилизации and Артефакты; Миссии, Новости и
слухи, Пропавшие жители, Отчёты empty in a new fortress), ~12 game days, reports log, 2 dwarf sheets (Мысли:
Недавние мысли and Память; Характер), stocks, 17 distinct tile hovers, Ctrl+F9 both ways. Files: work/live6b_capture.txt,
work/live6b_budget.txt, reports work/reports/live6_<screen>_<id> (ids 1795290945 and later).
Not reached (new fortress, nothing built, no jobs): trade depot / soil / cave floor hover (L13: the 17 surface tiles
showed full words, no abbreviation), track (H3), labels with numbers (H5), job cancel (L11), long names (L8/H8).
Seen: Ctrl+F9 both ways on the Характер page (English clean, «Аблел» back in Russian); recent thoughts Russian
(«Он испытал нежность, вспоминая беседу с другом.»: H1 frame works on Недавние мысли, not on Память, see W15).
Nothing ticked [x]: no [~] task was fully seen fixed.
W6 evidence (part 1 class): the world screen hover panel row 5 has no row for every site of kinds
"The Monastery Of <name>", "The Mysterious Lair Of <name>", "The Dark Goblin Pits Of <name>", "The Dark Goblin
Fortress Of <name>", "The Fort Of <name>" (trace: "no row for this piece"); reports world_site_monastery,
world_site_lair, world_site_goblinpits, world_site_fort, world_site_civsite; 16 names in work/live6b_capture.txt.
Human villages and elf retreats are Russian («Деревня людей «...»», «Лесное убежище эльфов «...»»).
Classes (continue W1-W11):
- [~] W12 World screen Артефакты list (world_artifacts): (a) artifact names "the elder darkness great axe",
      "... crossbow / amulet / ring / earring" no row (lowercase name + item type); (b) owner line "Last held by the
      human lord of chaos Thomal ..." -> «Последний владелец: лорд хаоса человека Томал ...» (race made a genitive
      after the title; the V3 rule order is «человек, лорд хаоса»); (c) a game-cut name with no space before "..."
      ("... cleric of change Slat...", "Ad R...", "Ethe...") matches no pattern -> whole line English; (d) the cut
      name goes to a second row («... человека Ити / ...», «... человека / O?us...»: accented letter lost as "?").
      Done 2026-11-22 (live unverified): (b) text.rs parse_np: a civilized race alone before a person is the race
      («человек-лорд хаоса», the V3 hyphen rule), not its genitive row; (c) a name cut with no space ("Slat...") is
      read as "Slat ..." and the dots go back on the word (only a wholly Russian result); (d) lib.rs wrap keeps " ..."
      with its word. 2 golden cases, wrap test; full-corpus diff against HEAD: 0 lines. Known issue: (a) the item
      line "the elder darkness great axe" reads as «большой секиры из древней тьмы» (the generic "the {1:np}" row gives
      the genitive; the list's caller is not told apart), and a name whose accented letter the game drew as "?".
- [~] W13 Wrong word sense in labels: reports log "Date: 17th Granite, 100" -> «Финик: 17 гранита 100 г.» (Date
      read as the fruit; «100 г.» an abbreviation) (fort_reports_log, pattern #19226 "{1}: {2}" + dict); stocks
      "Ballista arrow heads" -> «Головы из стрелы баллисты» (fort_stocks). Rule: label senses by screen (a "Date:"
      label is «Дата:»), item names by the item NP rule, years in full words (V7 rule).
      Done 2026-11-22 (live unverified): text.rs, before the patterns: "<Label>: <value>" whose "<Label>:" is a
      dictionary row takes that row and translates the value apart («Дата: 17 гранита 100 г.»; «г.» after a year is
      standard, Exceptions). "ballista arrow head(s)" noun (the stocks spelling of arrowhead): «Наконечники стрелы
      баллисты». 2 golden cases; full-corpus diff against HEAD: 0 lines changed.
- [~] W14 A short wording that is English: embark difficulty "Hard" (4 cells) stays "Hard"; trace "rule d1 dict
      [Hard]" en4 ru4, budget row `4 6 sprite Hard Сложно` (embark_difficulty). A dict row maps Hard -> Hard;
      check.py must reject a Latin target (and find the other Latin targets).
      Done 2026-11-22: check.py errors on an English word copied into ru/ru_full without a reason in the note
      (acronyms, product names and key names allowed: PRODUCT_WORDS): 61 hits -> 3 real rows (init file name, midmap,
      FMOD vca) got notes. "Hard" itself is a `wide` row: English in its 4-cell field by the P11 exception (no Russian
      word of 4 letters: «Сложно» 6), Russian where the field has room; it stays a known issue.
- [~] W15 Memory tab (Мысли -> Память) frame "[C:3:0:1]Fondness [C:5:0:1]remembering  [C:7:0:1]talking with a
      friend." English: emotion noun + "remembering" + circumstance, no pronoun, double space (unit_memories;
      work/live6b_capture.txt). The trace holds no row for it. H1 rows cover only "<Pronoun> was <emotion>
      remembering ...". Rule: the noun frame from the exe pieces (133 emotions as nouns).
      Done 2026-11-22 (live unverified): gen_thoughts.py table @emonoun (the emotion's noun of emotions.tsv, the
      Russian nominative from its accusative: -у/-ю/-ую -> -а/-я/-ая) and the frame "{1:@emonoun} {2:@memverb}  {3:@mem}."
      -> «Нежность, вспоминая беседу с другом.» (no pronoun: gender-free). Golden case; corpus 524 / 48.
- [~] W16 Tabs and labels with no room (P11, same class as W5): reports log tabs "Death" 5 cells («Смерть» 6),
      "Curses" 6 («Проклятия» 9) (fort_reports_log); embark panel "Sand" 4 cells («Песок» 5), "Some soil" 9
      («Немного почвы» 13) (work/live6b_budget.txt). Full wordings that fit, or the free cells after them.
      Done 2026-11-22 (live unverified): Curses «Порча»/«Проклятия». Known issues (no full word fits, English stays):
      Death (5 cells; «Смерть», «Гибель» 6), Sand (4; «Песок» 5), Some soil (9; no trace of what limits it). The
      other live6 P11 rows (Trees:, Points Left:, To recenter, the mineral list) are W1 followers.
- Observation, no report: the creature list row «Зон Нотонрисен, Мастер по металлу» shows cut at the panel frame
  as «... Мастер по метал» in the real window (the dump holds the whole text): text past its column clip. Take a
  report next session before any change.
Driving notes (part 2): Shift cannot be sent through the hook (push_key sets the event mod, the game reads the real
modifier state): the world screen (Shift+Y) was opened with a real key press (computer-use, game window allowed).
After that the window was 2560x1440 (grid 182x68): `drive.py t=` clicks work, `game.ps1 click X Y` takes client
pixels (= screenshot frame x 1.758). Real mouse clicks do not reach the game while the dev harness drives it.
Clicking a citizen's name only selects the row: the magnifier icon opens the unit sheet. World screen buttons need
`game.ps1 click` at the button pixel; ОК leaves the world screen.

## Player reports 2026-12-01 (screenshots + live session on the user's save Borushmeng and a new fortress)
- [x] X1 Whole text boxes stayed English: one 250 ms limit per whole box text, translate_markup read the whole
      three-color block first. Colored segments first; each sentence / segment / block its own 250 ms (fresh_budget),
      the text at most 1 s (TEXT_LIMIT). Test values_paragraph_segments. Live 2026-12-01: Ideals tab Russian.
- [~] X2 Values for "she" in the feminine: values.tsv ru_f (25 rows), tables @value_m / @value_f.
- [~] X3 "All craftsdwarfship is of the highest quality." (exe "All " + race word + "ship"): both words.
- [~] X4 Value change note "(a turn-around|a strengthening|less extreme after|due to <event> in <year>)" after a value
      (live: "views tranquility as ... (due to becoming a parent in 251), finds sacrifice ..."): text.rs noted_item reads
      the note by the rows "m:"/"f:" + note (gen_thoughts NOTE_KINDS x memories, line gender); list_slot splits at
      top-level separators and tries every " and " for table lists ("without debate and strife"). Trait change note
      "<trait>, after <event> in <year>." by the same rows. Golden cases.
- [~] X5 Statues / figurines: "This is a [q] <np> of <name>.", "The item is <q image> of ... [in M] [by <artist>].",
      header "<material> statue of <name>|a <np>", "In <container>", "It is coated with <x>.". Left: "The artwork
      relates to <event noun phrase> [during <collection>]." (legends nominalizations: "the taming of the carnotaurus of
      X by the human mummy Y in the early summer of 167"; no rows anywhere: a generator from the exe event functions).
- [ ] X6 Instrument items: "This is a well-crafted grown lychee wood thilìri." (instrument name alone, "grown X wood").
- [~] X7 Needs thoughts (exe 0x165bca0..: "after being unable to pray to X for too long", 60 needs), dead bodies
      ("after seeing a kea's dead body", "the ram X", a name), "didn't feel anything" with slot circumstances, memory
      forms ("being caught in the rain"), rites in temples; data/thoughts circumstances_extra.tsv, memories.tsv.
- [~] X8 Habits with a body part (exe 0x10fbb90 verb + his/her + part: gen_desc VERBS x BP) and a body part as the
      subject ("His voice trails off when ..." -> «У него голос затихает, когда ...», tables @habitp_m/f).
- [~] X9 Traits with a pronoun inside were composed from the wrong exe pieces ("is extremely confident of his skills
      with what could be called blind overconfidence"): 21 traits from the exe order in data/traits/t007_exe.tsv.
- [~] X10 Announcements: caravan arrival + trade sentiments, "<name> has created a masterpiece *<item>*!", artifact
      owner ("She offers it to X."), guildhall petition pieces (one row each), Deny «Нет»/«Отказать», job items
      ("Needs unrotten extract-bearing fish item.": lexicon l045_jobitems "item" + 28 adjectives), "Eat", "Brew plant
      drink", skill rust "(Rusty)", procedural creature prefstrings (11, vanilla_procedural creatures.lua),
      "<np> mangled corpse", food ingredients with a sex mark ("pond turtle, ♂ roast": text.rs, mark kept when one kind),
      food stacks and "minced/cooked" ingredients.
- [~] X12 Item descriptions drawn row by row (artifact mug: one addst piece per row, report_1796125271): the joiner
      broke at a row starting with a capital ("... image of Etur " / "Ringedoil the dwarf ..."). lib.rs wrapped_row: a
      row ending with the wrapper's space, 4+ words, same caller goes on. Test an_item_description_goes_on_at_a_capital.
      Live 2026-12-01: the mug description wholly Russian.
- [ ] X13 Embark tabs (L10): "Dwarves/Items/Animals", "Crucial/Labor/Combat/Other". Found live: func 0x1071450 draws
      each letter with 0xaf4810 (1x2 cells) from the BASIC_FONT glyph table (rva 0x23F_04D0, ours while Russian) into
      the sprite array gps+0x200 (marker 2 at gps+0x210), centered in 16 cells ((16 - len) / 2). A rewrite in
      prerender is too late (the pass is shown before it): tried and removed. Next: rewrite during the pass (hook a
      call drawn after the tabs, or patch the label std::string at [rbp+0x248] before the loop at 0x1074690).
- [ ] X14 Group symbol window ("The symbol of X", "Historical figure", "Tree", instrument names "Arek bells", the
      instrument description box): user, 2026-12-01: later.
- [ ] X15 Small: "Silver" in the world map mineral row stays English (no room: «Серебро» 7 > 6 before "Zinc");
      mod update dialog "Update"/"Update all" (rows exist, no room measured); "Hard" (known).
- [ ] X11 Steam comment "nobles screen shows an unknown spell instead of the position": not reproduced on 53.17 with
      this build (nobles list and assignment Russian, 2026-12-01). Likely a custom tileset/font (CP437 176-239 drawn as
      box glyphs) or dfint next to dfrus; ask the player for Ctrl+F10 report and their font/mod list.

Resume here (2026-12-05): release 1.3 published by the user (dfrus-20261205-1.3.zip, Workshop NUMERIC_VERSION 4).
User order: (1) legends mode, (2) adventure mode, later: save list names ("Borushmeng, "Rakedlash"      , Крепость").
Legends, figure pages (world region5 «Зловещие планеты», corpus work/legends2/): a page names its own figure by the
given name alone ("In 66, Ral became a bard in X") and same-race figures without the race; every such line was English.
Done: hook remembers the page figure from the header (text.rs page_subject/note_subject, `subject`; lib.rs lookup purges
cached lines with the name when the figure changes), slot kind `given` (one name word, gender from the header);
gen_legends: an auto twin of every event for the page figure (LATE rows, undated: GEN takes the date) and a `unit`
object form for same-race figures; divorce, "fought in X, an assault on Y", "in defense of", "stopped being a X";
birth sentence and family ranks (@kin, data/m1/s050_legends_hf.tsv), "b. N d. M", "(mayor, 67-77)", worship degrees;
tools/gen_prof_lex.py: 82 professions + 46 entity positions as lexicon nouns (l047). Known: links in a translated line
are clicked at the English word positions (the game's layout); same-race object names decline as masculine; body-part
wound events ("X's fourth toe, right foot was smashed by Y") have no rows.
Adventure (2026-12-05, tools/adv_start.sh: a dwarf hero of region5, no tutorial): creation screens, background and
religion sentences, attributes (@attr), civilization choice and description, compass (lib.rs: flag -1, letters mapped
in the hook: a one-letter dict row turned "Hotkey: S" into «Кнопка: Ю»), the big-font date (halves kept apart, the
█ fill = our «л» blanked: unfill), "Walk"/"1.000" (value_under), talk menu (keywords after "Keywords: " stay English:
KEYWORDS_AT; «Поиск:»), greetings, troubles, missing treasure, local ruler, rumors, inventory names (coins,
"Filled waterskin (X)"), statuses and tooltips seen Russian. Left: the travel map's W/E strip letters (direct buffer
writes, no addst); NPC answers not yet seen (directions, whereabouts, services); combat text (Ctrl+F3); the legends
tab garble of the user's screenshot (not reproduced); links in translated legends lines are hit at English positions.

Resume here (2026-12-04, usage limit): arena/save test tools and fixes committed (8174e5b, 2432d07, af44e96, next).
Tools: sh tools/dfhack.sh on|off|run (DFHack 53.17-r1 copied from the other Steam folder, overlays off; dev only),
tools/spawn.lua = dfrus-spawn (item/statue/floor/wall by quality, collect, scan, scaneng, desc), tools/arena.sh,
tools/embark.sh, tools/prep_scan.py, tools/probe.sh, drive.py wh= (wheel). Done: statue/engraving/item descriptions
(corpora work/arena/*), X13 embark tabs (code patch), prep list wrap of long names (W2 column rule), food of save
2026saveafg (work/arena/save_food.txt all OK offline), load list «Записей: N», divine item powers, artwork-relates rows.
Left: (1) books of the save: 820 lines of work/arena/save_items.txt fail ("It concerns ..." topics, "Title (X-bound
codex)" list names, scroll forms) -> gen_books; (2) decoration sentences with gem cuts ("encircled with bands of
rectangular X cabochons", "encrusted with round X cabochons and trillion cut Y", "well-crafted silty clay loam");
(3) cut item sheet header "{+gypsum plaster statue of a damse..." (game cuts); (4) corpus_sweep artform_sents 3 MISS
seen with the game running (timeout?): re-measure with the game closed; (5) live check of the last build (water,
prepared organs, Записей, tabs toggle seen OK). Run sh tools/dfhack.sh off before a release check.

Resume here (2026-12-01, end of session): release 1.2 built and verified by a clean reinstall from
dfrus-20261201-1.2.zip (uninstall clean, installer finds the game itself, hooks installed, lang=ru). Workshop package
build/workshop/dfrus updated (info.txt NUMERIC_VERSION 3, DISPLAYED_VERSION 1.2) and dfrus_item.vdf changenote; the
preview image is still the old one: the user sends the new picture as a file, then preview.jpg (< 1 MB) is replaced.
Nothing committed (the user did not ask). Tool paths point at this PC (D:\steam\steamapps\common\Dwarf Fortress 975370);
.toolchain/venv/pyvenv.cfg points at this PC's Python313. Next: X13, X14, X15, X6.

## Player requests (2026-11-22, for the Workshop update; user decisions)
- [~] R1 Language toggle Ctrl+F9 -> Ctrl+F2 (user decision: move it, Ctrl+F9 does nothing after). lib.rs SDLK_F9 and the
      Done 2026-11-22 (86cdd79): lib.rs hotkey() (test hotkeys: Ctrl+F2 language, Ctrl+F9 nothing), corner label,
      README, LIVE_CHECK.md, docs; info.txt and dfrus_item.vdf in the Workshop step. Live check: the smoke run.
      key filter (dfhooks_sdl_event), the on-screen hint «Язык: русский (Ctrl+F9)», README, LIVE_CHECK.md, info.txt and
      build/workshop/dfrus_item.vdf descriptions, comments. Ctrl+F2 is free in the game's interface.txt (F2 = hotkey,
      Shift+F2 = hotkey; Ctrl not bound). Ctrl+F10 (report) stays. Test: the key filter takes Ctrl+F2, not Ctrl+F9.
- [~] R2 Ctrl+F3 toggles the translation of combat text alone (default: translated). Combat text = the combat report
      rows (announcements of blows, wounds, dodges; the reports screen combat tab; the unit combat log), the class of
      work/combat_in*.txt. Russian UI stays; combat rows show the English the game drew. The state persists in
      dfrus/config.txt (combat=en|ru) and shows a short hint like the language one. Ctrl+F2 still switches everything.
      Test: a combat row passes through untranslated when the flag is off, a non-combat row still translates.
      Done 2026-11-22 (86cdd79, live unverified): gen_patterns flags its combat section "k" (2061 rows); Translator
      translate_with(input, combat) drops a translation that used a k row; the hook keeps COMBAT (config combat=ru|en,
      default ru), clears its cache on Ctrl+F3, label «Текст боя: русский/английский (Ctrl+F3)». Test
      combat_text_toggle.
- [~] R3 "Forgotten beast" is «забытая тварь» (feminine, the established term) everywhere. Today four renderings
      (2026-11-22 grep of data/): lexicon data/lex/l026.tsv «забытое чудовище» (neuter, all cases), patterns_ann
      «Пришло забытое чудовище {1}!» (3 rows), label data/m1/017.tsv «Забытый зверь», settings rows m1/008 and m1/013
      «забытых зверей», m1/002 «забытого чудища». These files are sources, no generator. Fix: the lexicon noun (all
      cases, plural «забытые твари», gender f for agreement: verbs, adjectives, pronouns, «Пришла забытая тварь»),
      the rows above, then a check.py rule rejecting «забыт* звер*», «забыт* чудовищ*», «забыт* чудищ*». Leave
      «забытой божественной» (s012, another phrase). Measure the rows before and after.
      Done 2026-11-22: check.py scans all data for «забыт* звер*/чудовищ*/чудищ*» (8 rows found -> 0); lexicon noun
      «забытая тварь» fa (all cases), «Пришла забытая тварь {1}!», labels «Забытая тварь», «забытых тварей», «забытой
      твари»; agreement «Забытая тварь погибла.»; corpus: 31 lines «тварь», 0 «забытое чудовище»; 3 golden cases.
- R4 Later (user: only if quick, else after the update): a player dictionary. The hook writes every English string it
      left untranslated to dfrus/untranslated.tsv (English + empty Russian column, deduplicated; capture=1 already
      collects them); a player fills dfrus/user.tsv, loaded at start above our dictionary. Not in this release.

## Hunt classes (moved from HUNT.md 2026-11-21): on-screen English the sweeps did not see
Each class has a generated corpus in tools/corpus_sweep.py (generator in brackets). The HUNT.md capture route is merged into LIVE_CHECK.md (one session). Baseline = HEAD 86014fe after the
move, corpus_sweep MISS / LATIN. Order of work: H2, H1+H4, H5, H3, H7 offline by rule; H6, H8-H11 evidence steps.
- [~] H2 Load screen save row: native name, gloss and date in one string: `Ogradushal Zustashzanginogék Durad,
      "Reasontreason the Ancient Creek-Camp of Beards" 17th Opal, midwinter, 100` (live1-3). save_rows (sample_rows.py):
      203 / 0. Rule: row pattern `{name}, "{gloss}" {date}`: name kept (transliterated), gloss and date by their rules.
      Done 2026-11-21 (aab50fb): engine rule (text.rs): a row with `" <digit>` splits at the closing quote; name with
      gloss and the date translate apart (4 slot-first date rows were tried first: every nested piece ran them, 782
      slow lines, epithet_sents MISS 0 -> 367: dropped). save_rows 203 -> 0, live1-3 MISS -1 each, slow 0; golden case.
- [~] H1 Unit thoughts and memories with the screen's color markup (exe 0x1a7220: pronoun, verb, 133 emotions,
      "remembering/reliving/dwelling upon"; circumstances 0xe44340): `[C:7:0:0]She was [C:1:0:1]interested [C:5:0:0]
      remembering  [C:7:0:0]a fine Trade Depot.` (live1). thoughts (sample_thoughts.py): 193 / 7. The memory form drops
      the caption's preposition and keeps a double space. Rule: memory frame with the circumstance as a noun phrase.
- [~] H4 Personality change memories `Became quicker to love.`, `[C:7:0:0]Became [C:5:0:1]more cheerful[C:7:0:0].`
      (exe 0x48be90, 100 change phrases; no row had any). changes (sample_changes.py): 200 / 0. Rule: table of the
      phrases + frame `Became {1}` without gender. Frame seen in the exe only: [~] until the memory tab is seen live.
      Done 2026-11-21 (H1+H4): the exe builds the circumstance from fixed pieces, so the captions now follow them:
      quality words fine..completely sublime and "tastefully arranged" + building type names (exe table 0x167cea8) are
      lexicon words (tools/gen_buildings.py -> data/lex/l044_buildings.tsv); engine rule np_free (text.rs): a Title
      Case noun after "a"/"an"/"own" is a common noun ("near a fine Trade Depot"); room/setting/tomb/meal/drink/item
      qualities are tables from the exe pieces (gen_thoughts @q_*: "a fantastic dining room" -> потрясающей столовой);
      a memory drops the caption's preposition (live1); grieved/raged are verbs of their own (@emov_*); "worried",
      "was in existential crisis", "didn't feel anything remembering", memories of the composed circumstances
      (yelling at a priest...); research topics translate (tr). H4: "Became X." -> «Теперь в характере больше
      жизнерадостности.» (no pronoun in the line: gender-free), "[Became X and ]learned to value/disdain Y" -> «теперь
      ценит/презирает Y» (@valacc). The catch-all "{1:any} has grown to become a {2:np}." moved to patterns_last (the
      np rule let it beat the "An animal" row: stray_animals LATIN 0 -> 587 -> 0). thoughts 193/7 -> 0/0, changes
      200 -> 0 (+66 learned-to lines); sampler fills follow the exe pieces; DFHack-only placeholders ([varying],
      [level], [a baby], [vermin], [syndrome], [interaction], art forms) are not sampled: shapes unknown (live). Live
      unverified (unit sheet Thoughts / Memories tabs in LIVE_CHECK.md).
- [~] H5 Label + number appended by code: `Throne Room 50`, `Garden Vegetables (10)`, `Status (10)` (L7 fixed rows one by
      one). label_nums / label_bare (sample_rows.py): 651 / 0 and 72 / 0. Rule: engine rule like " xN" (L2): translate the
      label, keep a trailing ` N` / ` (N)`.
      Done 2026-11-21: engine rule (text.rs, after every pattern): a Title Case dictionary label + ` N` / ` (N)` ->
      the row's Russian + the number ("Throne Room 50" -> Тронный зал 50). The sampler takes labels that are rows with
      Russian and are no pieces the game continues with a name ("Pray to", "We have"); label_bare dropped (a label
      without a row is ui_sweep's label class). label_nums 651 -> 0; golden cases. Live unverified.
- [~] H3 Tile hover track captions `chert Track (S)`, `siltstone Downward Track (EW)`, `Rough-hewn billon Track (NSEW)`
      (exe 0xe95210 x raws materials). tiles (sample_tiles.py): 820 / 0, every MISS a Track shape. Rule:
      `{material} [Upward |Downward ]Track ({dir})`, direction letters kept.
      Done 2026-11-21: track / upward track / downward track are tile nouns (l034, «рельс [вверх|вниз]»), the
      prefixes Shoddy/Exposed adjectives; engine rule (text.rs): a caption + ` (` N/S/E/W letters `)` -> the caption
      translated, the letters as С Ю В З («алевролитовый рельс вниз (ВЗ)»: Latin letters would stay English). tiles
      820 -> 0; golden case. Live unverified.
- [~] H7 Legends event verbs never measured (375 pieces, work/history_pieces.txt; 296 in no corpus):
      `... was bent toward supernatural vengeance upon ...`, `... refused an offer of peace from ...`. legends_verbs
      (sample_legverbs.py, plain frame "In 125, X <piece> <object>."): 112 / 37. Rule: per event function, rows by the
      exe pieces (as L6 in work/gen_legends.py).
      Done 2026-11-21: pieces mapped to 148 exe functions (work/h7_funcs.txt, literals in code order
      work/h7_fstrings.txt); new sampler tools/sample_legevents.py writes legends_verbs from 54 history functions'
      shapes (sample_legverbs.py removed: its frame gave shapes the game never prints). Baseline 405 / 95 of 644 ->
      0 / 1 (the 1 = a persecution follow-up sentence, L15). Rows in work/gen_legends.py "H7" block (relationships,
      masterpieces, attacks/scouts, raids, criminal orgs, battles and tactics, trips, fights, undead with @ghost,
      deaths active/passive, body parts with torture, moods, links stopped/ceased, expulsions, ransom, arrests,
      gambling, artifacts, written forms, coups), tables @dispute/@ghost; bridge noun (gen_buildings). Rules found on
      the way: (1) a tr-slot piece starting "the " tries its capitalized form first (text.rs tr_slot: a sentence after
      a date lost its capital, so "{1:any} was the victor." beat "The {np} {any} was the victor."); (2) an any slot
      never holds an opening date (date_lead); (3) the 12 season dates are one @seasonof slot, not 12 rows per
      free-slot row (patterns_legends 15.4k -> 5.4k rows, HEAD 8.4k); (4) catch-alls "was the victor", "was crucial
      to the coup", "{1:unit} was the very first to discover" moved ann -> last; "In a time before time, " date.
      corpus_sweep total LATIN 47 -> 45, slow 0; tests 35/35, 9 golden cases. Live unverified: the joiners of
      0xb84174 (tactics) and 0xb84a50 (clash) are the likeliest reading of the literal order (LIVE_CHECK.md §5).
- [ ] H6 Wrapped running text split by the joiner (lib.rs goes_into/add joins a next row only after a 2-piece row or a
      lowercase/digit start): `Greetings from the` / `Mountainhomes.`. wrap_split / wrap_whole (sample_wrap.py, then
      tools/count_wrap.py): 72 / 4 and 117 / 5; 30 split units from 16 sentences whose whole translates. Model assumption
      (one piece per row): evidence step, no change before the Ctrl+F10 report. LIVE_CHECK.md §2 and §4 (toolbar).
- [ ] H8 Names the exe abbreviates to fit (L8 siblings: `Stray Water Buffal Bll,  (Tm)`): not measurable offline;
      evidence step with L8 (LIVE_CHECK.md §4, long names).
- [ ] H9 Draw paths the hook does not see (L10 siblings: embark tabs): evidence step with L10 (LIVE_CHECK.md §3).
- [ ] H10 Projectile flight messages (exe 0xec5d80: ` skips across the water`, ` slams into an obstacle and blows
      apart!`): frame not read; adventure only. Evidence step LIVE_CHECK.md §6 (the frame from a report).
- [ ] H11 World-generated raws text (Lua generators secret, curse, blessing...: `ADV_NAME:Animate corpse`,
      `CDI:VERB:call upon the night`): lives in world.dat, no text copy. Evidence step LIVE_CHECK.md §6.
Why the sweeps missed these: no corpus of the joined row (H2, H5: number or gloss appended at run time), no corpus of
the exe composer (H1, H3, H4: the old rows came from DFHack captions or screenshots), one-world captures (H7), pieces
logged before the join (H6), cuts after composition and unhooked draws (H8, H9).

## User reports 2026-11-20: the layout rests (P9); done items in DONE.md
- [P9] U5 Legends, "Кодексы, свитки" list, right column: "<material>-bound codex" stays English for gems and stones
      ("Pipe Opal-bound ...", "Cat's Eye-bound ...", "Quicklime-bound ...", "Green Zircon-bound ..."); some materials
      work ("Кодекс в переплёте из ..."). Class: every written-content form x every material. Also one title English:
      "Do You Know The Wilds?" (question titles). Also a cell overflows its column ("Кодекс в переплёте из же" runs
      past the frame): no translation may draw past its column.
- [P9] U8 Abbreviations and glued labels: "Деревь.Скудно" (no space, abbreviation), "Тяж.", "Экон.:", "Осталось
      очк.384" (no space before the number). The user rejects abbreviations (HISTORY MISTAKES): full words, widen the
      field or shift the neighbor. Class: every label the width check shortened; list them from the build.
- [P9] U9 Embark items screen: tabs "Dwarves / Items / Animals" English; price "2 pts" next to "20 оч." (same column,
      two forms); "prepared green devourer heart", "prepared hungry head intestines", "prepared rutherer intestines"
      English (class: prepared <creature> <organ>); agreement "никелевый валики свитка" (adjective number);
      "биндингс из никелевой книги" (English word "bindings" transliterated: a transliteration slot accepted an English
      word); "мелодические трубки сибрека." cut with a period. Class: every embark item (raws x materials).

## Latest measures (2026-11-22 release session: W1-W16, V5, R1-R3; older ones in DONE.md)
- tests 52/52 (cargo test --release in hook/; was 46), golden cases +30 (W4, W6, W7, W8, W11-W13, W15, R3).
- corpus_sweep: 38 corpora, 35640 lines (item_names +28 ADJECTIVE shapes), MISS 524 / LATIN 48 (same), slow 0.
- ui_sweep: 15110 lines, MISS 4367: label 49 / sentence 4, fragment 898, debug 591, noise 2825 (same).
- sweep_all: gamelog 5196/5196, legends 941/1137 (+1), lua 100/492, raws_desc 951/951, raws_names 6737/7258.
- check.py 0 errors (new rules: cut words without a period, copied English words, slang, word/compound label,
  forgotten beast); check_shadow clean; check_lex 0 errors; check_generated all reproduce; count_short data
  abbreviated 0, cut 0; build_dist "dist ready".

## Parked (need the game or the user)
- P1 Live checks: tile hover joining rows, embark list overflow, workshops/trade/diplomacy/sieges, adventure mode.
  LIVE_CHECK.md step 1: install the current build_dist into the game and check the DLL date; the 2026-11-20
  screenshots came from a 3-day-old install.
- P2 DONE 2026-11-20: `dev=1` removed from the game's dfrus/config.txt (game was not running); now lang=ru only.
- P3 Audit 5 (struct offsets) and the cross-build signature test: need another player's exe. User poll 2026-11-21:
  no exe available, kept as an exception (on an unknown build the hook turns itself off and the game runs in English).
- P4 DONE 2026-11-21 (user poll): credits names of real people stay Latin ("Tarn Adams", "Sam Lantinga"): exception.
- P6 Mannerism samples with body parts: unit descriptions from a live fortress (dev dump of the unit sheet) to
  check "X his <bodypart> Y when ..." forms.
- P7 Color names alone ("carmine", "auburn": 111 raws NAME rows): translated inside phrases (@color, appearance,
  "carmine pig tail cloth"); find live where a color is drawn alone, if anywhere.
- P8 Adventure speech and rumors ("I hear that refugees calling themselves X ...", ~250 openers): the exe pieces are
  stored out of order, the sentence shapes need real lines: a capture (capture=1) from an adventure session.
- P9 Layout (U5 overflow, U8, U9 "трубки сибрека."): a Russian label longer than its field is cut by the hook with a
  period where the next text starts (lib.rs, "cut with a period") or overflows a frame it cannot see; the game itself
  abbreviates too. Field widths are known only on screen: run a capture (capture=1 writes dfrus/budget.txt: cells,
  stop, text) over the embark panel, embark items, legends lists and unit sheet; then give every row whose Russian
  exceeds its budget a shorter full-word translation (866 dictionary rows carry an abbreviation, 84 without a full form).
  User poll 2026-11-21: change nothing in this class until the capture of field widths (LIVE_CHECK.md).
  Done 2026-11-21 with work/live1-3_budget.txt (225 measured fields, 15 abbreviated drawn forms whose full form did
  not fit; rule: the full form shows only when shorter than the cells, +1 at background/edge): 11 rows got a
  full-word wording that fits (Embark «В путь», Stone use «Камень», Last played «Дата игры», Open/Closed cases
  «Открытые»/«Закрытые», Economy: «Финансы:», Siege engines «Орудия осады», Prepare fine meal «Хорошее блюдо»,
  Sort units by job/name/skills «Сортировка по ...»). Left: Easy/Hard (4 cells, no Russian word fits), Autosave
  (8 cells), Very deep soil / Light / Heavy aquifer (measured 0 = overwritten by another text: width unknown);
  "Загрузка объектов..." is no abbreviation. The other ~850 abbreviated rows were not drawn in the captures:
  the next capture session measures them (LIVE_CHECK.md).
  live4 2026-11-21 (work/live4_budget.txt, 144 fields): world-gen parameters measured at 37 cells (Very deep soil,
  Light/Heavy aquifer: the full forms fit and show); 2 abbreviated forms whose full form did not fit got full words:
  Finalizing civ mats «Сырьё народов... (» (22 cells), Finalizing art «Культура... (» (14; full «Завершение
  искусств», no slang «арта»). Autosave/Easy/Hard decided with P11 (below).
- P10 Instrument piece names outside the fixed list ("sibrek melodic tubes") and a lone lowercase instrument name ("oddom"): not in exe strings or raws; need the
  world's generated instrument raws or a capture of the embark items screen.
- [~] P11 No cuts (user, 2026-11-21): retire the hook's "cut with a period" (lib.rs display, both branches) and every
  "…"/"..." cut of a Russian text. A row with no room past the English gets a full wording that fits its field
  (budget files work/live*_budget.txt); a field never measured goes to LIVE_CHECK.md for a capture, never a cut.
  Measure before/after: the count of cut rows in the captures. The "Сырьё народов... (" / "Культура... (" rows of P9
  live4 are cuts too: give them full wordings.
  Done offline 2026-11-21 (3619f62, 22212db): lib.rs: both cut branches gone; display and by_rows take the free
  cells of their layer (layer_room = the L13 room rule: up to a text start, a frame sprite or another background),
  by_rows tries full then short (pick_wording, test pick_wording_never_cuts); no room -> English + a P11 line in
  budget.txt (cells, length, P11, English, Russian). text.rs: game-cut titles come whole (no Russian cut to the
  English width); a cut generated name keeps whole words + the game's "..."; a cut list keeps whole items + "...".
  Data: work/p11_full_forms.py: every abbreviated short form -> its full form (54 rows without one written in
  full words; «Мин./Минимальное число X» -> «Минимум X»); engine {N?1|2-4|5} after a number slot (count_form):
  «30 очков», «11 сохранений»; «Мораль/страх: выключены». Measured fields that no longer fit (work/p11_fit.py):
  Autosave «Авто» (8 cells, full «Автосохранение»: «авто» = automatic, a word, no period), Siege Operating
  «Орудия осады» (13). Easy/Hard: exception (below). Measures in the section above. Live unverified (LIVE_CHECK
  "Сокращения и обрывы"); the next capture's P11 lines get their wordings by the cells.
- P5 Steam Workshop update: blocked by Steam review (user side).

## Exceptions (not errors)
- Easy/Hard in a 4-cell field before an icon (live1): no Russian word of 3 letters; `wide` rows, English there and
  «Легко»/«Сложно» where the field has room (P11, 2026-11-21).
- "и т. д." / "и т. п.", "г." after a year and "шт." after a count: standard Russian writing, not label abbreviations (count_short).
- "..." after whole words of a list or name the game cut (it marks what the game dropped; no Russian word is cut).
- ui_sweep `noise` and `debug` classes; ALERT button (user decision).
- Credits names of real people stay Latin (P4, user decision 2026-11-21).
- File format names: XML («Экспорт XML», V11).
- Key names as printed on keys (Backspace, Insert, Print, Lgui/Rgui, Shift+F2...); Lanczos (scaling filter name);
  "Dwarf Fortress" (game title).
- ui_sweep label class after T4 (49): developer messages the debug regex misses (Attempted to..., Placed farming
  entity..., Machine node...), binary garbage with real-looking words (Hcs H, E fff), credits names (P4), and sentence
  starts the game continues without a space (I've, You begin, This chanter): those are T6.
- legends captures (sweep_all legends): rows cut at the field width ("Snosstrospng..."), the capture's doubled rows
  ("X... x..."), names whose accented letter was lost as "?", progress rows; whole sentences translate (probed).

## Decision log
- 2026-11-22 user report after the release build (screenshot): alert "Adder 1 is fighting!" English. Exe pieces
  (0x1612300): name + " is " + "fighting!" | "hunting." | "sparring.": gen_patterns rows in the combat section (flag k:
  Ctrl+F3 shows them English) «Гадюка 1 сражается!», «… охотится.», «… ведёт учебный бой.»; gen_you adds «Вы
  сражаетесь!»; 3 golden cases; corpus 524 / 48; package and zip rebuilt, installed. Live unverified.
- 2026-11-22 release ready (resume here): fix session done: W1-W8, W10-W16, V5 fixed offline ([~], live
  unverified except R1); W9, W12(a), Death/Sand/Some soil/Hard (no word fits the cells) are known issues; R1-R3 done,
  R4 later. Checks all pass, no measure worse (section "Latest measures"). Installed 2026-11-22 (game closed;
  config lang=ru, capture=1, combat=ru). Smoke check (dev=1, removed after): main menu Russian; Ctrl+F2 -> English
  menu, again -> Russian with the hint «Язык: русский (Ctrl+F2)»; Ctrl+F9 nothing (dfrus.log: no language line);
  Ctrl+F3 label «Текст боя: английский/русский (Ctrl+F3)», config combat=en/ru (work/release_smoke_dfrus.log).
  Workshop package (not uploaded; build/ is git-ignored): build/workshop/dfrus = build/dist + info.txt
  (NUMERIC_VERSION 2, DISPLAYED_VERSION 1.1, keys Ctrl+F2/Ctrl+F3), dfrus/config.txt = lang=ru only; files:
  README.md, dfhooks_dfrus.dll, dfrus-common.ps1, dfrus/config.txt, dfrus/dict.tsv, dfrus/fonts/curses_640x300.png, dfrus/fonts/curses_800x600.png, dfrus/fonts/curses_square_16x16.png, dfrus/fonts/tab_curses_640x300.png, dfrus/fonts/tab_curses_800x600.png, dfrus/fonts/tab_curses_square_16x16.png, dfrus/lexicon.tsv, dfrus/names.tsv, dfrus/patterns.tsv, info.txt, install.cmd, install.ps1, redist/dfhooks-LICENSE.txt, redist/dfhooks.dll, uninstall.ps1.
  build/workshop/dfrus_item.vdf: keys in the description, backslashes doubled (dfrus\dfrus.log), changenote:
  «Версия 1.1. Клавиши: язык теперь переключается Ctrl+F2 (Ctrl+F9 больше ничего не делает); новая клавиша Ctrl+F3 переключает перевод боевых сообщений отдельно от интерфейса (выбор запоминается в dfrus\\config.txt). «Forgotten beast» теперь везде «забытая тварь». Переведено: мысли и воспоминания дварфов, легенды и хроника (события, личности, артефакты), подписи мест на карте мира, подсказки клеток и рельсы, предметы высадки («гигантские железные лезвия топора»), списки применения камня, вкладки и заголовки окон; строки больше не обрезаются и не сокращаются: где полный текст не помещается, остаётся английский. Отчёт об ошибке: Ctrl+F10. Известные ограничения: часть узких полей остаётся на английском (Hard, Death, Sand), обрезанные игрой названия предметов, падеж в списке артефактов на карте мира.»
  Zip: dfrus-20261122-a7a5bec.zip (build/dist, 19 files; replaces c4584b7). Upload (user): steamcmd +login <Steam login>
  +workshop_build_item "D:\Claude work place\DF\build\workshop\dfrus_item.vdf" +quit. Next: a live check of the
  [~] W classes (LIVE_CHECK.md), then R4.
- 2026-11-22 R1-R3: Ctrl+F2 language, Ctrl+F3 combat text (flag on generated combat rows), «забытая тварь» by
  the lexicon noun and a data-wide check.
- 2026-11-22 V5: breadcrumb tabs carry whole words only, no "..." (no cuts, no cut marks).
- 2026-11-22 W10, W11: slang and compound-label checks in check.py; the trait sentence from its exe pieces.
- 2026-11-22 W8: confirm row counts agree by the count form. W9 left as a known issue (no safe completion).
- 2026-11-22 W14: a copied English word in data needs its reason; "Hard" stays the documented 4-cell exception.
- 2026-11-22 W15: the memory tab frame is a generated row set (emotion noun + verb + memory), no pronoun.
- 2026-11-22 W12: race before a person always by the hyphen rule; game-cut names without a space read as with one.
- 2026-11-22 W13: a label row with its colon wins over a free-slot row; the value translates on its own.
- 2026-11-22 W7: item adjectives of the raws are tied to their item noun (lexicon `i`), so "giant" stays a creature
  elsewhere; checked by a full-corpus diff against HEAD.
- 2026-11-22 W4: a list of uses is read item by item before the catch-alls; titles ("X, My Life"), names with a
  profession and sentences after a name keep their pattern rows (checked by a diff against HEAD).
- 2026-11-22 W6: site labels by the generator (dark and raceless kinds), no lowercase raceless rows (legends).
- 2026-11-22 W5+W16: fixed tabs take a short full word that fits and keep the long one as ru_full (drawn where the
  measured room allows): «Жильё», «Связи», «Порча». Death/Sand/Some soil: known issues (no word fits the cells).
- 2026-11-22 W1-W3: the next piece of a row follows the cursor (a follower is no neighbour; a column that stays is
  fixed); centered labels never touch the next one; wrap only a lone item; count_short finds long and unperioded
  cuts, rows rewritten by the P11 generator. "Plant" header «Плоды» (6 cells), "Prof" «Дело» (5 cells): full words
  that fit. corpus_sweep 524 / 48 before and after.
- 2026-11-22 live check 6 end (resume here): sections "Live check 6 part 1" (W1-W11) and "Live check 6 part 2"
  (W12-W16, W6 evidence). The game is closed without saving; dev=1 removed; capture=1 stays. Next: a fix chat takes
  the classes in this order (most visible first): W1, W2, W3, W5+W16, W6, W4, W7, W13, W12, W15, W14, W8, W9, W10,
  W11; then the player requests R1, R2, R3 (R4 later). Each fix: failing test from the named report/trace first (evidence rule), then the rule, measure before and
  after. Every fix stays [~] until a live check sees it. Still unseen live: L11, L13 (trade depot, soil, cave floor),
  H3, H5, L8/H8 (need a fortress with a depot, track, jobs).
- 2026-11-22 live check 6 part 1 end (resume here): section "Live check 6 part 1" (W1-W11, evidence, seen fixed).
  The game is still running (fortress «Менгамас», region6, paused, dev=1). Next: a live-check chat finishes the
  route (world screen and its views, announcements and reports log, memories, LIVE_CHECK §4: trade depot hover,
  track, labels with numbers, job cancel, Ctrl+F9), then quits without saving and removes dev=1. Fix order after it:
  W1, W2, W3, W5, W6, W4, W7, W8, W9, W10, W11.
