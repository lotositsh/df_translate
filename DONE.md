# DONE: history moved out of PLAN.md (append, newest first)
- 2026-11-21 fix session after live check 5 end: V1-V9, V11-V13 fixed offline [~], V10 evidence
  (static: tabs drawn glyph by glyph, fix candidate recorded, no code), L9 [x]. All checks pass (Latest measures);
  build installed 19:46. Next: live check 6 (fortress part, LIVE_CHECK §4, plus the V1-V13 steps); then fix what it
  finds by the same order (report -> failing test -> rule -> corpus -> [~]).
- 2026-11-21 fix session after live check 5: V1 (6f45033), V2 (e390c6a), V3 (f065975), V4 (d11484c),
  V6 (b1cd11a) fixed offline, [~]. Next, in order: V5 (breadcrumbs, 15 cells), V7, V8, V9, V10 with L10/H9 (evidence
  step only if the trace shows no tabs), V11, V12, V13; then the other open no-game tasks; then every check of "Latest
  measures", install if the game is closed, ready prompt for live check 6 (fortress, LIVE_CHECK §4).
- Latest measures (moved) (2026-11-21 session end, HEAD after P11, L16; older ones in DONE.md)
- count_short: data abbreviated 858 -> 0, cut 0, wide 984 -> 986 (Easy/Hard); live1-4 fields drawn abbreviated with
  the current data 16 -> 0; P11 misses 0 (no capture since the change).
- count_short also scans pattern rows: 0 («(подзаб.)» -> «(подзабыто)»; «шт.»/«г.» are unit marks).
- corpus_sweep: 37 corpora, 35547 lines, MISS 486 / LATIN 43, slow 0 (was 518 / 44). Generated corpora 0 / 0 except
  H6 wrap_split 72 / 4, wrap_whole 117 / 5 (legends_verbs 0 / 1 -> 0 / 0 in b7d7a92: a sentence left English on the
  exact pass sends the whole line to the any-case pass; translate() breaks slot cycles). Capture corpora:
  legends_in 23 / 29, legends_capture4 136 / 1, live1-4 89+10+12+21, golden_en 6 / 0, bk_in 0 / 3.
- ui_sweep: 15110 lines, MISS 4366 -> label 49 / sentence 4 (Exceptions), fragment 897, debug 591, noise 2825.
- sweep_all: gamelog 5192/5192, legends 940/1137 (was 927), lua 100/492, raws_desc 951/951, raws_names 6737/7258.
- tests 38/38; check.py 0 errors (now also abbreviations); check_shadow clean; check_lex 0; check_generated all
  reproduce; build_dist "dist ready"; installed 2026-11-21 15:17 (game closed; config keeps capture=1).
- [x] L9 Main menu paragraphs: "Visit your own retired and ruined settlements." stays English inside a Russian paragraph;
      toolbar help pieces ("Set hauling routes for " + key): check what is on screen.
      2026-11-21: offline the whole sentence translates («Посетите свои ушедшие на покой и разрушенные поселения.»);
      the capture logs a wrapped row ("Visit your") before the joiner joins it, and "Set hauling routes for " is a
      piece the game completes with a key. Evidence step in LIVE_CHECK.md (Ctrl+F10 on the paragraph and on the
      toolbar tooltip); no change without the report.
      Evidence 2026-11-21 (report_1795225769): the row "Explore, quest, fight, and perform.  Visit your " was
      translated alone sentence by sentence (ru70 > en48, "Visit your" left English), so it never started the running
      text that the next rows finish. Fixed: lookup() treats a text whose open last sentence stayed English as
      untranslated (open_tail), the joiner collects the 3 rows, the whole paragraph translates (probe). Test
      open_tail_cases. Live unverified. The toolbar tooltip part has no report yet.
      Seen fixed in live check 5 (2026-11-21, pshot work/live5_m3.png: all three mode paragraphs Russian on hover).
      The toolbar tooltip part goes on as H6 (LIVE_CHECK §4).
- 2026-11-21 live check 5 end: d5c7be1 recorded classes V1-V13 from the game (section "Live check 5":
  reports work/reports/live5_*, capture work/live5_capture.txt, widths work/live5_budget.txt; L9 seen fixed live).
  Next, in order: V1 (embark item list: name field room check, " pts" agreement with a separately drawn number),
  V2 (legends English event sentences, "In" -> «Ин»), V3 (HF slot with a title / unnamed kind), V4 (P11 rows ->
  full wordings by their cells), V6 (cut last word never glossed), V5 (breadcrumbs), V7-V9, V10 with L10/H9, V11-V12
  by decision, V13 tools. Each: report -> failing test from its trace -> fix the rule -> corpus before/after ->
  [~] until the user sees it in the game. Then a new live check (fortress part, LIVE_CHECK §4).

Done tasks, older measures, audits and decision-log entries. Read only when a task needs its history.

## Moved 2026-11-21 (live check 5 end)
- 2026-11-21 session end (resume here): done P11 [~] (3619f62: no cuts in the hook, layer room, P11 lines in
  budget.txt; 858 abbreviated rows -> full words; number agreement {N?..}), L16 [~] (22212db: «Кодекс: <материал>»,
  game-cut titles whole), Autosave «Авто», Siege Operating «Орудия осады», Easy/Hard exception. Decision: with no
  room the English stays (as `wide` rows always did) and the field is logged, because a cut is forbidden and a
  shorter wording needs the field's width. Built and installed 14:54, again 15:17 after b7d7a92 (legends_verbs 0 / 0). Open, each with its reason: L8/H8, L10/H9, H6,
  H10/H11 wait for the live session (evidence steps). Next: the LIVE_CHECK.md session; then each report -> failing
  test -> fix -> tick after the user sees it, and the capture's P11 lines -> full wordings by their cells.

## Moved 2026-11-21 (session end after P11, L16)
### Measures (2026-11-21 session end, HEAD after H7, L15, live4, P9; older ones in DONE.md)
- ui_sweep: 15110 lines, OK 10745, MISS 4366 -> label 49 / sentence 4 (Exceptions), fragment 897 (pieces, measured as
  sentences in corpus_sweep), debug 591, noise 2825.
- corpus_sweep: 37 corpora, 35547 lines, MISS 518 / LATIN 44, slow 0. Generated corpora 0 / 0 except legends_verbs
  0 / 1 (a persecution follow-up after an artifact name with " in ") and H6 wrap_split 72 / 4, wrap_whole 117 / 5
  (wait for live evidence). The rest are capture corpora: legends_in 23 / 29, legends_capture4 142 / 1 (row cuts),
  live1-4 89+10+12+47 (credits, key letters, menu pieces before the joiner, codex cut titles L16), golden_en 6 / 0
  (cases that stay English), bk_in 0 / 3.
- sweep_all: gamelog 5192/5192, legends 927/1137 (was 913; rest = capture artifacts), lua 100/492 (pieces), raws_desc
  951/951, raws_names 6737/7258 (PREFSTRING pieces, colors P7).
- tests 35/35; check_generated all reproduce; check_shadow clean (now also unit-first rows); check.py 0 errors;
  check_lex 0; build_dist "dist ready"; installed 2026-11-21 14:27 (game closed; config keeps capture=1).

## Moved 2026-11-21 (session end after H7, L15)

## Baseline (2026-11-20, commit 60512bd)
- ui_sweep: 15110 lines, OK 10742, MISS 4369 -> noise 2886, debug 578, fragment 628, label 273, sentence 4.
- sweep_all: gamelog 5133/5177, legends 904/1137, lua 100/492 (fragments; whole beast sentences 328/328),
  raws_desc 951/951, raws_names 6736/7258 (colors, PREFSTRING pieces standalone).
- corpus_sweep: 4306 lines, MISS 461, LATIN 496 (artform LATIN 347, legends_in MISS 30 / LATIN 74,
  item_sents LATIN 22 = placeholder name "Urist McAxe", appearance_strings MISS 235 = pieces, legends_capture4 MISS 161).
- tests: 31 passed.

## Re-measure after the audit fixes (2026-11-20, after 14a1741..HEAD)
- ui_sweep MISS 4369 -> 4365; by class: label 273 -> 49 (all listed under Exceptions), sentence 4 (FMOD/debug),
  fragment 897 (pieces; covered rule by rule, see T6), debug 591, noise 2824.
- corpus_sweep (real errors only, see its docstring): MISS 461 -> 189 (157 are legends_capture4 capture artifacts,
  23 legends_in row cuts), LATIN 496 -> 36 (legends_in row cuts 32, bk_in cut item rows 3); slow lines >=150 ms: 7.
- sweep_all: gamelog 5133 -> 5177/5177, legends 904 -> 911/1137 (rest = capture artifacts), lua 100/492 (pieces; whole
  creature sentences 328/328 in beast_sents), raws_desc 951/951, raws_names 6736/7258 (PREFSTRING pieces 958/958 as
  sentences, colors P7).
- tests 31/31; check_generated: all reproduce; check_shadow: clean.
Remaining to "done": T6 adventure speech fragments (~250 openers, needs sentence shapes), festival/ceremony events,
T10 lint drift, T11 slow lines, parked P1-P7.

## Live session 2026-11-21 (first game run of HEAD; capture in work/live1_capture.txt, widths in work/live1_budget.txt) (done items)
- [x] L1 Name gloss drawn with its closing quote only: `Kinthief"`, `Kinthief "` (the opening quote is drawn apart).
- [x] L2 Repeat count after an announcement: "The weather has cleared. x2" (translate the sentence, keep " xN").
- [x] L3 Embark item rows with the price in one string: "<item> 30 pts", " pts" alone; instrument pieces "<material>
      leather sibrek bags" (P10: the world's generated instrument; piece words from the exe generator).
      Done: engine rules (text.rs) for a name's closing half `X"` / `X "` (-> Вор родства", the game's own opening
      quote stays), " xN" after a sentence, leading spaces kept like trailing ones (" pts"); patterns_last "{1:tr}
      {2:num} pts". The instrument pieces already translate (мешки сибрека из кожи вапитицы). "4 x 4" is notation
      (x = times; patterns.tsv has it, the short-line filter skips it): exception. live1 MISS 153 -> 138.
- [x] L4 Item name forms the sampler lacked: "live honey bees [N]", "withered cabbage(s) [N]", "(cabbage seeds Bag (pig
      tail))", "-Cloth Bin (pecan wood) <#1>-", "a colony of bumblebees", "<name>'s family heirloom", "Merchant (Caged)".
- [x] L5 Tile hover: constructions "mudstone Up/Down Stairway", buildings "Bed", "Unusable Dense meadow-grass Upward Slope".
- [x] L6 Legends events: "X received its name in S from Y in order to sanctify Z as the item was a favorite possession.",
      "X was convicted of theft by E and imprisoned for a term of nine years."
      Done 2026-11-21 (work/gen_legends.py, pieces from 0xba19b0 naming, 0xb95720 conviction, 0xb72380 clauses):
      chained clauses (one literal clause + table @circ, never two bare table slots: that row ran on every sentence
      past 250 ms); naming [in S] [from X] [after defeating Y]; conviction head with agreement + one tr slot for
      'of <@crime> [by E] [fooled/machinations/behest] [and <punishments>]', terms @term in words to 99, arrest and
      surveillance openers (dated rows), interrogation sentences (1-4 people). Tables in data/m1/t_legends.tsv
      (generated). live1 MISS 99 -> 91, legends_capture4 157 -> 142, slow 0; 11 golden cases.
- [x] L7 Labels: "Two saves", "17 assigned 17 present", "Custom Detail 1", "N/A", "4 x 4", "Prepare for the Journey to X",
      "10 skill picks left", "Skills (10)", "Felsite 50", "Not", "Vanilla Languages" (mod names); save names stay.
- [x] L12 Body part words: one foot is «стопа», the other «ступня» (left/right rows translated apart).
      Done 2026-11-21: 22 side rows of foot/flipper (two batches: l003 «стопа», l004 «ступня») dropped, the engine
      composes left/right/front/rear/ordinal + base noun; forefoot and lower foreleg pairs made one noun (лапа,
      предплечье); check_lex.py: a left row and its right pair must share the head noun (and allows '/' in forms,
      which l034 «лестница вверх/вниз» needs: check_lex failed on HEAD and would have stopped build_dist).
## Re-measure at the end of the task list (2026-11-21, after 9168d1b..e0314e1)
- ui_sweep: 15110 lines, OK 10745, MISS 4366 -> label 49 / sentence 4 (all listed under Exceptions), fragment 897
  (pieces; measured as whole sentences in corpus_sweep), debug 591, noise 2825.
- corpus_sweep: 24 corpora, 26363 lines, MISS 186 / LATIN 32, slow 0. Real-error corpora (all generated ones,
  epithet_sents new) 0/0; left: legends_capture4 MISS 157 / LATIN 1 and legends_in 23 / 28 (capture row cuts and joined
  list rows), bk_in LATIN 3 (cut item rows), golden_en MISS 6 (cases that must stay English).
- sweep_all: gamelog 5182/5182, legends 913/1137 (rest = capture artifacts, Exceptions), lua 100/492 (pieces; whole
  creature sentences 328/328 in beast_sents), raws_desc 951/951, raws_names 6736/7258 (PREFSTRING pieces: 958/958 as
  sentences in pref_sents; colors alone: P7).
- tests 31/31 (0.8 s); check_generated: all generated files reproduce; check_shadow: no catch-all shadows a later row;
  check.py 0 errors (110 width warnings = P9); build_dist: dist ready, DLL exports present.

## Code audit (ponytail-audit, 2026-11-20, hook/src + scripts + tools)
1. Must fix: `win::install_hooks` patches hook 1, then fails on hook 2 (VirtualProtect) and returns Err: hook 1 jumps
   into a detour whose original pointer (ORIG) is 0 -> the game crashes instead of running in English.
2. Must fix: ORIG is stored only after every function is patched (lib.rs init): a game thread that calls addst between
   patch and store calls address 0. Fix with 1: build trampolines, publish them, then write the jumps.
3. Must fix: `scripts/install.ps1` writes its manifest at the very end. A failure after a foreign file was moved to
   dfrus\backup leaves no manifest, so uninstall cannot put it back. Fix: write the manifest after every file.
4. Should fix: literal NUL bytes in byte strings at lib.rs:1840-1841 make grep/rg treat lib.rs as binary. Use `\0`.
5. Should fix (parked, needs another exe): graphicst field offsets (lib.rs:152-160) are fixed to 53.17 while functions
   are found by signature. A build with a changed struct writes to wrong memory. Smallest guard: at init check
   dimx/dimy are sane (80..1000) and screen pointers non-null, else stay English.

## Tasks (ranked by impact; tick in the same commit as the change; [P9] = done except the layout rest, parked as P9)
- [x] T1 code audit fixes 1-4 (hooks all-or-nothing + published before patching; installer manifest per file; NUL).
      Done-check: tests pass; grep finds text in lib.rs; install.ps1 manifest written in Install-DfrusFile.
- [x] T2 coined words in art-form / instrument sentences stay Latin (artform LATIN 347, golden ~20): the made-up
      instrument, scale, rhythm names ("thayama", "izeg", "nel") go through the coined slot (transliterated, declined).
      Fix the generator (work/gen_artforms.py slot kinds), not rows. Done-check: corpus_sweep artform LATIN <= 5.
- [x] T3 legends_in MISS 30 / LATIN 74: classify (wrapped tails, '?' in names from capture encoding, theft lines,
      positions) and fix the largest class by rule. Done-check: legends_in MISS+LATIN halved, then near 0.
      Result: 104 -> 51, all 51 left are capture artifacts (rows cut at the wrap, joined list rows): Exceptions.
- [x] T4 ui_sweep labels 273 + sentences: adventure actions (Pinch, Gouge, Shear, Ignite, Smelt, Suck...),
      invitations, Make raw... Group by exe function (tools/func_strings.py), translate with the house briefs.
      Done-check: sweep_classes label <= 30, every remaining one listed as exception.
- [x] T5 gamelog 44 misses: job cancel "X, Profession cancels Job: Reason.", "An animal has grown to become a Stray X",
      births, combat with item wrappers "({«+iron spear+»})". Done-check: sweep_all gamelog misses 0.
- [x] T6 ui_sweep fragments 628: speech fragments ("I hear that ...", "You prepare to shoot") need whole-sentence
      corpora from their exe functions; build corpus, then patterns. Done-check: new corpus in corpus_sweep, MISS 0.
      Exception: adventure speech and rumors (P8, need captured lines).
- [x] T7 raws_names 522: decide per class whether it is shown alone (colors after "it produces", dyes) or only inside
      sentences (PREFSTRING: already whole-sentence checked). Done-check: misses split; standalone ones translated.
- [x] T8 Corpus hygiene: appearance_strings/book_strings are pieces (MISS expected); placeholder "Urist McAxe" is not a
      game name. Replace with whole-sentence samplers or exclude with a reason. Done-check: corpus_sweep documents it.
- [x] T11 Slow lines: 7 corpus lines take 150-250 ms (limit 250 ms, then English): long art-form clause chains and
      cut legends rows. Done-check: corpus_sweep "slow" = 0.
- [x] T10 Lint drift: `python -I tools/check.py data/m1/*.tsv data/dict.tsv` reports 6402 errors (2045 "ru has no
      Cyrillic", 248 duplicate en, ~1000 width > budget) and build_dist.sh does not run it. Sort into real errors vs rows
      the check does not understand (tables @x:, sentence files), fix the check or the rows, then run it in the build.
      Done-check: check.py 0 errors and called from build_dist.sh.
- [x] T9 Memory pending classes (pending-trait-mannerism-site-classes): verify facets, mannerisms, site labels,
      lone instrument names by probe. Done-check: probe lines listed in Decision log.

## User reports 2026-11-20 (11 screenshots, read by the helper chat)
The screenshots are SAMPLES of error classes. Do not fix the shown rows or this save. For each class: find the rule,
generator or check that produced it, measure the whole class with a corpus, fix the rule, re-measure.
The game ran the build installed 2026-11-17 22:14 (dfhooks_dfrus.dll and dfrus/*.tsv); HEAD is newer (build/dist
2026-11-20 21:32). So first probe every sample against HEAD: a sample that already translates is fixed, but the class
still needs a corpus. Bigger finding: the corpora report ~100% while these screens show English, so these screens are
not in any sweep. Closing that gap is the real task (U0).
- [x] U0 Coverage gap: add the sources behind the screens below to the sweeps (sweep_all / corpus_sweep), so each class
      is counted, not seen. Done-check: every class U1-U10 has a corpus line with MISS before the fix and 0 after.
- [x] U1 Item names in the unit sheet "Вещи" list stay English with wear/quality marks: "((-«iron war hammer»-))",
      "((+steel shield+))", "((-pig tail left glove-))", "((+bismuth bronze high boot+))". T5 fixed marks only inside
      gamelog patterns (text.rs item_marks). Class: every item name (raws item types x materials x quality/wear/
      decoration wrappers ( ) (( )) - + * ≡ ☼ « » x X) as drawn alone. Corpus: generate them from the raws.
- [x] U2 Unit sheet header "Ilral Obokân, Hammerdwarf" / "Ustuth Rithidron, Speardwarf": native name in Latin and
      profession in English (the nickname line below is Russian). Class: "<native name>, <profession>" headers;
      names must be Cyrillic (memory translate-everything), professions from gen_professions.
- [x] U3 Job-cancel announcements: "Tirist Dumatudar, Dwarven Child cancels Pen/pasture Stray Dog (Tame): Animal
      недоступно." (profession "Dwarven Child", job with "(Tame)" suffix, reason half English, gender of «недоступно»);
      "...отменяет работу «Огранка»: Нужно: неогранённые самоцветы из самоцвета." (material slot repeats the noun).
      Class: every job x profession x reason the game can print; corpus from the exe pieces, not from one log.
- [x] U4 "An animal has grown to become a Stray Donkey." / "Stray Reindeer Bull." English. T5 says fixed: probe on HEAD.
      If still English, the class is creature caste names (Reindeer Bull, cow, hen ...) in the Stray slot.
- [x] U6 Embark site panel: the gloss of a site name stays English in quotes ("Kinthief", "Westmines", "Staffswallowed")
      while the native name is Cyrillic. Class: name glosses by formula (docs/NAMING.md) on this panel.
- [x] U7 Embark hint "To recenter, press wasd or hold+drag the middle mouse button." English (PROGRESS noted an empty
      key slot in that data row).
- [x] U10 Embark items, category «Инструменты»: the list holds no tools but minecarts, wheelbarrows, stepladders,
      scroll rollers, book bindings, bookcases, pedestals, display cases, altars, dice and instrument pieces (the game's
      TOOL item type). Find the English label of that category: if it is "Tools" (item type TOOL = misc. objects),
      «Инструменты» is a word-for-word gloss that misleads (hand tools are «Орудия копания»); rename it by content
      (e.g. «Утварь», «Приспособления»). Class: every category/item-type label translated by the word, not by what it
      holds; check all embark and stocks category labels against their contents. Sources: data/m1/001.tsv:15 "Tools"
      (short «Тулзы», full «Инструменты») and data/m1/018.tsv:226 "Instruments" «Инструменты»: two labels, one Russian
      word. The user rejects «Тулзы»: no slang, calques or English loanwords to fit a width (same rule as U8); fix the
      field width instead.

U results (2026-11-21, corpora in tools/corpus_sweep.py; samplers tools/sample_items.py, sample_units.py, sample_names.py):
  U1 item_names 10198 lines, MISS 366 -> 0 (marks are an engine rule now); U2 unit_headers 124, U3 job_cancels 329,
  U4 stray_animals 587: 0 on HEAD already (T5), one LATIN found and fixed (job names Smooth/Detail wall/floor as actions);
  U5 book_forms 1317 -> 0 (The Wilds titles, wood-adjective codex); U6 name_glosses 7233: 0; U7 key_hints 18 -> 0;
  U9 covered by item_names (book bindings, scroll rollers agreement, instrument pieces) -> 0.
  Left: U5 column overflow, U8 abbreviations and U9 "cut with a period" are one layout class (P9); U9 piece name
  "melodic tubes" has no source in exe or raws (P10).

## Decision log (older entries, newest first)
- 2026-11-21 session end (resume here): done H7 [~] (05d1e9c: per-function legends corpus 405/95 -> 0/1; engine:
  tr-slot "the " tries "The " first, date_lead, @seasonof dates: patterns_legends 15.4k -> 5.4k rows), L15 [~]
  (a6067d7: persecution, clauses, collection names with ordinals; book titles with a figure's name, text.rs
  hf_name; check_shadow unit-first rule, 37 ann rows -> last), live4 capture/budget + reports copied to work/
  (a6067d7), P9 live4 (b26ec9a). Built and installed 14:27. The report folders 1795225429/432/476/480/843/893 no
  longer exist in the game folder (only 1795250859 = main menu on the 06:20 build, L9 evidence already fixed offline;
  1795250924 = codex column, L16): L8, L10, L11 cut, L9 tooltip stay evidence steps in LIVE_CHECK.md. Open, each with
  its reason: L8/H8 (no static trace of the vowel-dropping function), L10/H9 (draw path unseen), H6 (joiner model),
  H10/H11 (adventure) wait for the live session; L16 waits for the user's wording (asked; superseded: decide it yourself, Working rules). Next: the user's answers
  (L16 wording, Autosave / Easy / Hard), then the LIVE_CHECK session; each report -> failing test -> fix -> tick
  after the user sees it.
- 2026-11-21 session end (resume here, context): hunt classes moved into this file (H1-H11), corpora in corpus_sweep
  (2fb86b6), HUNT.md retired, its capture route merged into LIVE_CHECK.md (c28134c). Fixed offline [~]: H2 save row
  (aab50fb), H1+H4 thoughts/memories/personality changes (684dba5), H5 label + number (126fc31), H3 track tiles
  (0afc77d). Measures: corpus_sweep MISS 2726 -> 583 / LATIN 86 -> 79, slow 0: generated corpora all 0 except
  legends_verbs 112/37 (H7) and wrap_split/wrap_whole 72/4, 117/5 (H6, waits for live evidence); the rest are the
  old capture corpora (legends_in, legends_capture4, live1-3, bk_in, golden_en). Tests 35/35, check_generated clean.
  NOT installed: the game is running (another chat processed reports earlier: L9, L13 fixed, not installed either).
  H7 finding: legends_verbs is a plain frame of mine ("In 125, X <piece> Y.") and mostly gives shapes the game never
  prints ("died the human X.", "was a null pointer.", debug pieces): rebuild it per event function first (xref each
  uncovered piece with tools/pe.py xref, read the frame with tools/func_strings.py, generate the corpus and the rows
  in work/gen_legends.py as L6 did), then fix by rule. Next, in order: H7; when the user has closed the game: copy
  dfrus/capture.txt + budget.txt to work/live4_capture.txt / live4_budget.txt (add live4_capture to corpus_sweep),
  the report_* folders not yet used (1795225429, 432, 476, 480; L8, L10, L11 cut, L9 tooltip: failing test first),
  L15, L16 (from reports 1795225893, 1795225843); P9 with the new widths; then step 4: ui_sweep + sweep_classes,
  corpus_sweep, sweep_all, tests, check_generated, check_shadow, check.py, check_lex, build_dist, results here,
  install (game closed, never launch it); then ask the parked questions in one message in Russian.
- 2026-11-21 session end (resume here, context): live session running; Ctrl+F10 works (L14). From reports:
  L13 fixed (b4b20cd, by_rows grows into free cells), L9 fixed (0c25699, open_tail), both [~] and NOT installed
  (the game is open: install only after the user closes it). New tasks L15 (legends persecution/scouts/pillaging
  ordinals), L16 (codex column cut titles + width). Another session works in this checkout at the same time
  (hunt classes H*, edits hook/src/text.rs, tests/golden.tsv, tools/gen_patterns.py): build with its own
  CARGO_TARGET_DIR, test our changes in a clean worktree, commit only our files. Next: when the game is closed,
  copy dfrus/capture.txt + budget.txt to work/live4_*.txt (corpus_sweep), collect the report_* folders, build_dist
  + install; then L15, L16, the remaining reports (L8, L10, L11 cut, L9 tooltip).
- 2026-11-21 session end (resume here): done L6 [x] (legends naming chains, convictions), L11 [~] (gem class word;
  the «Бродя.» cut is L13/P9), L12 [x] (side body parts, check_lex pair rule), P9 (11 labels fit the measured widths);
  L8/L9/L10 are evidence steps (no static trace of the vowel-dropping function; L9/L10 text translates offline).
  Tests 33/33, check_generated, check_shadow, check.py, check_lex 0 errors, build_dist OK, installed 06:20 (game
  closed; config keeps capture=1). LIVE_CHECK.md rewritten: one session, Ctrl+F10 first, a report per open bug.
  Next: wait for the user's session; each report_* folder -> a failing test (L14 harness) -> fix (L8, L9, L10,
  L11 cut, L13) -> ticks only after the user sees them fixed; copy capture/budget as work/live4_*.txt, add to
  corpus_sweep, then P9 with the new widths.
- 2026-11-21 session end (resume here, usage limit): done L14 [~] (Ctrl+F10 report, live unverified), L4, L5, L7.
  Next, in order: L6 legends (both families missing whole: "X received its name [in S] [from <O>] <circ>." with chained
  circumstances, and "<S> was convicted of <crime> by <E> and imprisoned for a term of <N years> / sentenced to death /
  exiled / beaten / N hammerstrokes" (exe pieces near " and imprisoned for a term of "; get the order with tools/pe.py
  xrefs + tools/func_strings.py), rules in work/gen_legends.py; L11, L12 offline; L8 (exe drops vowels before addst:
  needs the abbreviating function hooked, else exception); L9/L10/L13 -> evidence steps in LIVE_CHECK.md (Ctrl+F10 on
  the main menu paragraph, toolbar help, embark tabs, hover box over a trade depot); P9 with work/live*_budget.txt;
  then tests, check_generated, check_shadow, build_dist, install (game closed), LIVE_CHECK.md rewrite.
- 2026-11-21 L13 fix installed; capture of the second run in work/live2_capture.txt / live2_budget.txt (add to
  corpus_sweep with live1).
- 2026-11-21 session end (resume here): live session in progress (the user plays and sends screenshots; capture=1 is
  on in the game's dfrus/config.txt). Done: start crash fixed (ed901f2, installed), live capture as corpus live1_capture,
  L1-L3 (not installed yet: the game was open). Next, in order: when the user closes the game, copy dfrus/capture.txt
  and budget.txt again into work/live1_capture.txt / live1_budget.txt (the session grew them), re-run corpus_sweep;
  then L4-L12 by rule (largest class first, from the capture, never from one screenshot); then P9 with the measured
  widths (live1_budget.txt); install the build (build_dist + install.cmd, game closed) and remove capture=1 when the
  user is done with live checks.
- 2026-11-21 session end (resume here): every task ticked; U5/U8/U9 rests = layout class P9 (parked: needs the field
  widths of a live capture). Done since a0fb1b1: T3 rest (9168d1b), T9 (e0314e1), re-measure (section above),
  LIVE_CHECK.md. Measures: corpus_sweep 26363 lines MISS 186 / LATIN 32 (capture artifacts only), ui_sweep label 49 /
  sentence 4 (exceptions), gamelog 100%, tests 31/31, check_generated / check_shadow / check.py clean, build_dist OK.
  Next: nothing without the user. After the user's LIVE_CHECK session (capture.txt, budget.txt, dfrus.log): P9 (rows over
  their measured budget get a shorter full-word form), P10, P6, P8 from the captured lines, measured with corpora as before.
- 2026-11-21 T9 (done, probe): the exe facet function (0xe40c93) has "is intellectually stubborn, rarely changing <his>
  mind during a debate regardless of the merits" (the "once he's made his mind up" of the old note is no exe form):
  translates, he/she. Facet rows flagged wide (990 rows in m1, e.g. "He often finds himself changing his mind ...")
  have only a full form: drawn where the frame has room (markup boxes wrap, so unit sheets get it); a fixed field too
  narrow keeps English: layout class P9. Instrument names: "copper oddom" -> оддом из меди, "-copper oddom-", "Oddom",
  "The oddom is a small handheld percussion instrument." translate; a lone lowercase "oddom" has no known screen (item
  names always carry a material): P10 asks for it in the live capture. Site labels and mannerisms: probed 2026-11-20.
- 2026-11-21 T3 (part 3, done): names with an epithet. New corpus epithet_sents (tools/sample_epithets.py: every
  epithet figure of the legends XML and as many plain names x "<name> of <entity>", theft "during The [Nth] Rampage of
  <name> in <site>.", a false identity, the spire): LATIN 377 -> 0. Engine rules (text.rs): a name slot (any/unit) never
  ends inside its epithet ("Ura Tombdust the Ghost| of Burying of The Rough Scorpion": after "the [Adj] X of" comes one
  bare capitalized word, an entity starts with "The"); an any slot never holds " during " (it took the clause into the
  thief's name); the tr slot length cap 240 -> 400 bytes (a dated sentence with two epithet names is longer; corpus time
  and slow lines unchanged). Generator (work/gen_legends.py): theft during a rampage without "and brought to" puts the
  event in the genitive (во время второго буйства X в Y); a false identity (exe 0xb90e6f) "the elf the bard X of E" ->
  выдав себя за эльфа X, барда («E») (no quotes inside quotes). legends_in LATIN 31 -> 28; the rest are row cuts.
  3 golden cases; tests 31/31.
- 2026-11-21 user poll: P4 credits names stay Latin; Tools = «Утварь» and Crafts = «Ремёсла» confirmed (U10); P9 layout:
  wait for the captured field widths, no short synonyms before that. The resume order no longer asks P4.
- 2026-11-21 session end (resume here): done U10, T6 (rest: P8 adventure), T11, T10, T3 part 2 (circumstances).
  Commits cf30551..HEAD. Measures: corpus_sweep 25667 lines, MISS 186 / LATIN 35 (legends_in 23/31 and
  legends_capture4 157 are capture row cuts, golden_en 6 expected misses), slow 0; tests 31/31 (0.8 s); check.py 0
  errors (now in build_dist); check_generated clean. Next, in order: T3 rest (names with an epithet before "of <entity>"
  / "during <event>", a false identity in quotes: build a corpus from the legends XML historical figures with epithets),
  T9 (facet "intellectually stubborn", lone instrument name "oddom"); then re-measure everything (ui_sweep +
  sweep_classes, corpus_sweep, sweep_all, tests, check_generated, check_shadow, build_dist) into this file; then
  LIVE_CHECK.md in Russian (step 1 install the current build, check the DLL date; one session over U1-U10, P1, P6, P8,
  P9, P10); then ask P4 and new parked questions in one message.
- 2026-11-21 T3 (part 2): circumstances. The exe's reason table (func 0xb72380, ~110 phrases: "after a nightmare", "to
  gather information", "from afar", "as an heirloom of the X family after the death of Y", ...) is appended to history
  events; an `any` slot before it swallowed it as part of a name ("написано в Routsparkles after a nightmare"). Rule in
  work/gen_legends.py (CIRC, first rows of patterns_legends): "{1:tr} <circumstance>." -> "{1}, <ru>.", the sentence
  before it translated whole; values of "due to a belief in X" are a table @belief (dict.tsv). Measured on 2581 legends
  lines before/after: one line changed (the fixed one), no regressions. Corpus occasion_sents +119 circumstance lines:
  MISS 0, LATIN 0. Left in T3: names with an epithet before "of <entity>" / "during <event>" ("Sog Sportesteem the Gleam
  of Bristling during ...", "Ura Tombdust the Ghost of Burying of The Rough Scorpion"), a false identity in quotes ("the
  elf the bard Gica Fogblanket of X"); the other legends_in lines are rows cut at the wrap (capture artifacts).
- 2026-11-21 T10: check.py now follows the loader (text.rs load_dict): table rows (@name:) are pieces (no width, edge
  space, colon or Cyrillic check; 2045 "no Cyrillic" were @inum/@numw digits); width over the English length is a
  warning (no measured budget: layout class P9), over a budget column an error (0 such); a row without Cyrillic needs
  its reason in the note (key names, the "+" button); flag r (right-aligned) known; duplicates compare live rows only.
  The 215 real duplicates were dead rows (the build concatenates m1/*.tsv then dict.tsv, last wins; dict.tsv holds the
  reviewed terms): removed by tools/dedupe_dict.py, screen unchanged (corpus_sweep identical, tests 31/31). Fixed rows:
  "Other" had a leading space, ALERT keep row had an empty ru. check.py: 6403 -> 0 errors, run by build_dist.sh
  (log in build/check.log).
- 2026-11-21 T11: measured first (counters in the probe): ~95% of a slow line went to the could_match filter, all ~50k
  patterns scanned for every nested slot piece (~150 calls x 1.5 ms). New pattern index in text.rs (PatIndex: patterns
  keyed by the first 12 bytes of their first literal, or for a slot-first pattern the last 12 bytes of the last
  literal; slot-at-both-ends patterns always tried; candidates merged in file order, so the first match is unchanged;
  rebuilt after a loader runs). Result: corpus_sweep 55 s -> 7 s, test suite 2.2 s -> 0.8 s, slow lines 14 -> 0, and two
  art-form sentences that had timed out now translate. Then the art-form misses left were real gaps of the generator
  (work/gen_artforms.py): "[count] [lengthy|brief] unrelated passage(s)" (exe 0xdf0700 order), "all repeated one times",
  beat name lists of 5..16 beats (were 2..4). artform MISS 4 -> 0. corpus_sweep: the "?" -> é capture repair now only on
  capture corpora (a title may end in "?").
- 2026-11-21 T6 (part 2): festival/ceremony shapes read from the exe function that writes an event collection's summary
  (0xd5e9f0): "A holy period dedicated to <deity> [centered around the divine aspect of <sphere>] occurred in <site>.",
  "A fair / A festival commemorating <event> / A recital of <work> / A <x> race / A procession ... occurred in <site>."
  (+ "  It started at ..."): rules in work/gen_legends.py (OCC), sphere slot @bsphere, a one-name title ("Empires") as a
  name slot. New corpus occasion_sents (tools/sample_occasions.py: every sphere, every written work of the legends XML x
  every shape): 478 lines, MISS 0, LATIN 0. "After a polite discussion with a local rival/local rivals, X has claimed the
  position of P of E." (exe 0x147d730, fortress succession): two rows in patterns_ann. T6 left: adventure speech (P8).
- 2026-11-21 U10: "Tools" and "Instruments" are neighbours in one exe table (0x768c84..: the civ resource / embark
  item categories, 64 labels: Leather .. Cups/Mugs/Goblets); "Tool" (0x566f48) is the TOOL item type name. Checked all 64
  against their contents: Tools/Tool -> «Утварь» (was slang «Тулзы» / «Инс.»), Instruments full «Музыкальные
  инструменты», Crafts «Крафт» -> «Ремёсла» (the same string names the workshop group and a sphere), Legwear full
  «Нижняя одежда» (underwear) -> «Одежда для ног», «Мелк.огр.гемы» (slang) -> «Мелкие самоцветы» (+ Large), ropes one
  word «Верёвки». The hook already picks short/full by free cells and cuts before the next column, so no width hack.
  Left in the list: abbreviations «Дер.», «Пит.», «Сем.», «Шёлк. мешки» ... are the P9 layout class.
- 2026-11-21 session end (resume here): done U0-U9 (layout class -> P9, piece names -> P10) and the code review of
  c2ed346^..HEAD (hook/src, scripts, tools; ponytail-review): no bugs in hooks/installer; fixed: golden cases for the new
  engine rules, check_generated also runs gen_names.py. Measures: corpus_sweep 25070 lines, MISS 190 / LATIN 36 (old
  corpora unchanged: capture/row-cut artifacts; artform 3->4 is a 250 ms timeout flip), new corpora all 0; slow lines 14
  (T11); tests 31/31; check_generated, check_shadow clean. Next, in order: U10 (added 2026-11-21 in another chat: the Tools/Instruments category), T6, T11 (slow lines: key-slot and item-mark
  steps run before patterns, check their cost), T10, T3, T9; then re-measure all, write LIVE_CHECK.md (with the P9
  capture of field widths and P10), ask P4 and new questions in one message.
- 2026-11-21 U0-U9: every class now has a corpus generated from its source (raws, exe tables, language words,
  dictionary rows), not from the screenshots. Engine rules: item marks (quality, decoration, foreign, wear x/X/XX) are
  taken off, the name is translated, the marks go back (10 wrapper rows removed, they missed «x», ≡, ☼, {..}); the
  lexicon's English words are never coined names; a dictionary row with an empty key slot ("press  or") also reads the
  line with the key in it; a wood adjective binds a codex. Data: plural-only nouns marked p (check_lex now stops such
  rows), job names as actions, The Wilds topic, two key slots in Russian rows.
- 2026-11-20 end of session state: commits c2ed346..HEAD. Measures: ui_sweep MISS 4365 (label 49 / sentence 4, all
  exceptions), corpus_sweep MISS 189 / LATIN 36 (capture and row-cut artifacts) / slow 7, gamelog 5177/5177, tests 31/31,
  check_generated and check_shadow clean, build_dist OK. Next session: T6 rest (adventure speech, festival/ceremony
  events), T11 slow lines, T10 check.py label-file awareness; then the parked questions (P1, P3-P7) after the user's
  answers.
- 2026-11-20 T10 (triage): check.py 6402 errors = width over budget 3715 (sentence/table files: the hook re-wraps running
  text, budgets apply to labels), "no Cyrillic" 2045 (1998 generated instrument rows with slot-only Russian, 40
  number rows), spaces 355, duplicate en 231 (dict.tsv loads last and wins: deterministic, no screen effect), font
  characters 5 (false: dashes are drawn as a hyphen by encode_char; check.py fixed). To finish T10 the check must
  learn which files are labels; no screen text depends on it.
- 2026-11-20 T6 (part 1): fragments 897 (after debug-first classification); 121 appear in no pattern or dictionary key
  (build/fragment_uncovered.txt, made by the inline script in this session: fragment text searched in all pattern and
  key English). Written by rule from the exe pieces: thefts, kidnappings, defaced engravings, death by fire, bait traps,
  unpowered jobs, coin images, petitions (guildhall/temple/residency/citizenship satisfied/ignored), item positions on a
  body (Stuck in / Sewn into / Strapped to / Wrapped around), war causes. The catch-all "{1:any} has been ignored."
  moved from patterns_ann to patterns_last (it swallowed the petitions). Left: festival/ceremony/procession events
  (" occurred in ", " centered around ": shape unknown without samples), "After a polite discussion with a local
  rival," (continuation unknown), adventure speech ("I saw", "I hear that ...", ~250 openers: adventure is last by the
  user's priority).
- 2026-11-20 T7: raws_names misses = 398 PREFSTRING pieces + 111 color names + 13 others. New corpus work/pref_sents.txt
  (tools/sample_prefs.py: every creature x every PREFSTRING as the sentence the game builds): 958/958 translate, so the
  pieces are not errors. Found on the way: the unit slot took "He" for a name ("He любит: ...") once the pronoun rows
  sat below "{1:unit} likes": unit() now refuses pronouns, and gen_desc puts the pronoun rows first.
- 2026-11-20 T9 (probe): site labels OK (Крепость дварфов, Тёмные ямы гоблинов); mannerisms "when X" OK, "whenever" was
  missing (added, всякий раз, когда), "holds her breath" added; facet "is intellectually stubborn, rarely changing his
  mind about a debate once he's made his mind up" still MISS; lone instrument name "oddom" (no material) still Latin.
  Mannerisms with a body part between pieces ("cracks his knuckles", "clicks his tongue") are composed from the creature's
  body: need real samples (P6). New tools/check_generated.sh: found hand rows in patterns_legends (33), patterns_desc
  (21), s021_books (6, UI rows -> dict.tsv) and patterns_you stale after gen_patterns: all fixed, check passes.
- 2026-11-20 T4: sweep_classes counts a string the exe only has with a trailing space ("Ignite ", "Make raw ") as a
  fragment (the probe trims the space, so it looked like a label): label class 273 -> 49. Translated the real whole
  labels left: Portrait, Ride, Steam (flow type; the old keep row assumed the store name, the exe has only the flow).
- 2026-11-20 T5: gamelog 5133 -> 5177/5177. Rules: professions as nouns (tools/gen_professions.py -> data/lex/l041,
  race forms from raws PROFESSION_NAME: speardwarf = копейщик); item marks ({«+x+»}) around a noun phrase slot are kept
  around the declined phrase (text.rs item_marks); job names = verb piece + object (gen_patterns JOB_VERBS);
  "with the shaft of his X" = древком X; caravan/liaison arrival lines; sweep_all feeds CP437 bytes (it fed UTF-8, so
  every line with «» or accented names was a false miss).
- 2026-11-20 T3 (part 1): legends_in LATIN 74 -> 35, MISS 30 -> 23. Most legends_in rows are screen rows cut at the
  wrap (second sentences alone translate: probed), and "?" stood for lost accented name letters (corpus_sweep puts é
  back). Real fixes: age names "The Age of X and Y" by pattern (work/gen_legends.py), title case counts content words only
  (odd_case) and a Title Case noun phrase is a noun in the any-case pass (np_at). All ages one word «Эпоха»
  (data/review/ages.tsv). work/gen_legends.py now holds the 33 rows that had been appended to patterns_legends.tsv by hand
  (HAND block): rule: a generated file is changed only through its generator. Golden "Histories of Sloth" removed: Sloth
  is not a vice in the exe (Greed, Avarice, Jealousy, Cupidity, Gluttony).
  Open in T3: event noun phrases inside "a telling of the story of X, <list>"; "Ритуал прошёл в «Спасителей помощи»"
  (name case after в); artifact names in "In 72, X was offered/found"; "after a nightmare" circumstance.
- 2026-11-20 T2: new slot kind `made` (names.rs `made`, text.rs Kind::Made): a word the frame says is made up is
  transliterated even when it is also English (beat "emu", move "ari"); `coined` stays strict for item names. Art-form
  instrument counts go after the name in digits ("астан (2)") so no number agreement is needed. A Russian sentence that
  starts with a made-up word is capitalized. artform LATIN 347 -> 4 (rhyme schemes ABAAB, spacing 1-xx-O), golden 17 updated.
- 2026-11-20: ui_sweep raw MISS count is mostly binary garbage and debug text; added sweep_classes.py so the done
  criterion measures labels and sentences. Fragments are measured as whole sentences in corpus_sweep.py.

## Latest measures (2026-11-21 fix session after live check 5, HEAD after V1-V13; older ones in DONE.md)
- tests 46/46 (cargo test --release in hook/), 18 golden cases added or corrected (V2, V3, V6, V12).
- corpus_sweep: 38 corpora (live5_capture added), 35612 lines, MISS 524 / LATIN 48, slow 0 (start of session with
  live5_capture: 549 / 45; the LATIN +3 are wrapped capture rows "... by The" that now translate up to the cut and a
  capture name whose accented letter was lost: exceptions). live5_capture 63 / 2 -> 48 / 6.
- ui_sweep: 15110 lines, MISS 4367: label 49 / sentence 4 (Exceptions), fragment 898 (+1: the lone piece "In" is no
  name «Ин» any more), debug 591, noise 2825.
- sweep_all: gamelog 5196/5196, legends 940/1137, lua 100/492, raws_desc 951/951, raws_names 6737/7258.
- check.py 0 errors; check_shadow clean; check_lex 0 errors; check_generated all reproduce; count_short data
  abbreviated 0, cut 0, pattern rows 0 («род.»/«ум.» gone); build_dist "dist ready"; installed 2026-11-21 19:46
  (game closed; config lang=ru, capture=1).

