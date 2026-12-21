# Progress

> Historical log up to 2026-11-20, facts only. Its process rules (pause protocol, Sonnet batches, "work at maximum", "do not ask the user", live checks allowed) are void. Current state and working rules: `PLAN.md` in the project root.

Last update: 2026-11-14 ~02:30 local (UTC+5), session 2 continued overnight (lead: Opus 5.5). Rules: `docs/BRIEF.md`. Decisions: `docs/ARCHITECTURE.md`, `docs/NAMING.md`. This file is state only.

## Pause protocol (user rule: stop at 95% of the plan limit, resume after reset)
- Check `get_usage` at phase boundaries and before launching agents. Measured cost on the Pro plan: one 350-string Sonnet batch is about 5% of a 5-hour window; one lead turn about 1% (1.5% once the session context passes 200k tokens). Stop launching at 80%.
- Limits on 2026-11-13 16:00 (they were raised or reset during the day): weekly Fable 14%, weekly all-models 24%, reset 2026-11-19 20:00 local. The 5-hour window is the tight one. A lead turn in a session with a large context costs 2-4% of the window: prefer a FRESH session (read this file and `docs/BRIEF.md` only), few lead turns, bulk work on Sonnet agents. One 250-sentence batch costs about 3.5% of the window.
- Before pausing: accept or leave batches (state below), build, commit, update this file, uninstall from the game folder. The scheduled task `dfrus-resume` exists but is disabled; the user resumes by hand ("continue").
- User direction 2026-11-13: translation work first, the game is launched once at the end to verify everything together. Do not spend lead turns on game runs in between.
- Only one lead session at a time may write to this folder.

## Handoff (2026-11-13): the lead role moves to another model
The user moved the lead off Fable because it used too much of the plan limit. Session 2 (Opus 5.5 lead) did s014-s015, markup, normalization and M2 l001-l016; at its end everything accepted is committed, build/dist is built, the game folder is untouched (uninstalled), no agents run, `work/m2/in` holds used inputs l013-l016. State at the first handoff: everything accepted is committed, `build/dist` is built from it, the game folder is uninstalled, no agents are running, `work/m1s/out` is empty, the scheduled task `dfrus-resume` is disabled.

Overall estimate by the previous lead: about 35% of the brief. M0 done, M1 about 90%, M2-M4 not started. Rows processed: 10,090 of 26,170 (39%), but the 15,200 fragments are M3 work (patterns + lexicon), not row-by-row translation. Nothing was seen in fortress mode yet.

How the work was done (keep it, it is cheap):
- The lead writes almost nothing itself. Bulk translation goes to Sonnet agents: Agent tool, `subagent_type: general-purpose`, `model: sonnet`, prompt = the text below the `---` line of `docs/BATCH_BRIEF_SENTENCES.md` (labels: `docs/BATCH_BRIEF.md`) with `NNN` replaced. Two or three batches in parallel, one input file each.
- Accepting a batch, two shell commands: (1) print 6 random rows of each output file and read them (wrong gender, wrong meaning, copied English, length); (2) `python -I tools/accept.py work/m1s/out/s*.tsv`, `python -I tools/check.py data/m1/*.tsv data/dict.tsv` (must report 0 errors), `sh tools/build_dist.sh`, `git commit`. Then update the Coverage lines here.
- `work/` is gitignored. The inputs `work/m1s/in/s014.tsv` (250 rows) and `s015.tsv` (175 rows) are on disk. If they are lost: `python -I tools/make_batches.py build/en_source.tsv sentence work/m1s/in 250`, rename with an `s` prefix; the last two files should be the untranslated ones (compare their first rows with `data/m1/s013.tsv` to be sure).
- Fixes found by looking at a screen go to `data/review/<screen>.tsv` and are applied with `tools/review.py` (never append duplicates to `data/dict.tsv`: lint fails).
- Hook code: `hook/src/lib.rs` (hooks, width measurement, dev commands), `text.rs` (dictionary, encoding), `win.rs` (WinAPI). Tests: `sh tools/cargo.sh test`.

Shell pitfalls on this PC: every path has spaces, quote them; Bash heredocs turn `\\` into `\` (write scripts with the Write tool); foreground `sleep` is blocked in Bash (use `Start-Sleep` inside `powershell -Command`); PowerShell prints Cyrillic garbled (cosmetic, files are fine).

User directions that are not in `docs/BRIEF.md`: do not ask the user to decide things, decide and continue; translation first, launch the game once at the end; spend few tokens (few lead turns, one combined shell command per step); stop at 95% of the plan limit.

## Environment
- DF 53.17 Steam win64, PE timestamp `0x6AEA05A1`; DFHack 53.17-r1 in its own Steam folder, never launched (no `dfhooks_dfhack.ini` in the game folder yet).
- Project-local toolchain in `.toolchain/` (Rust gnu, Python venv with capstone/pefile/pillow): `sh tools/cargo.sh test`, `sh tools/build_dist.sh`.
- Game user data: `%APPDATA%\Bay 12 Games\Dwarf Fortress` (no saves). `errorlog.txt`/`gamelog.txt` in the game folder are the game's own files.
- Subagents: `model: sonnet` = `claude-sonnet-5-5` (confirmed). Skills present: ponytail, oh-my-claudecode, karpathy-guidelines; `rea` is not installed (`tools/pe.py` is used instead).
- Game folder right now: **uninstalled** (after each test run `uninstall.ps1` is called).
- Screenshots (`tools/game.ps1 shot`) were black on 2026-11-13 morning (display off). Not retried since. Screen text dumps and clicks work regardless.

## Milestones
| Milestone | Status |
|---|---|
| Phase 0 recon + docs | done |
| M0 vertical slice | done except the label check (defect 1) |
| M1 interface | all text batches done: labels 20/20, sentences 15/15, markup (help/tutorial) 4/4; normalization pass done. Not seen in fortress mode |
| M2 vocabulary | lexicon done for all 3171 raw names (items, materials, colors, shapes, body parts, positions, creatures, plants); not seen in game |
| M3 descriptions/log | rule-based: combat log + deaths (`data/patterns_gen.tsv`, 728/743 real arena lines), 79 announcement patterns (`data/patterns_ann.tsv`, gender-free for names), unit descriptions: 1652 He/She trait sentences (`data/traits` -> `tools/gen_traits.py` -> `data/m1/st_traits.tsv`), multi-sentence paragraphs split by the engine; fortress lines not seen live (no world) |
| M4 adventure/legends | started: 74 history-line patterns (gender-free, `data/patterns_ann.tsv`), not seen in game (no world) |

### M0 gate (all in the real game)
- [x] Main menu in Russian, re-centered (screenshot `build/shot2.png`).
- [x] Ctrl+F9 toggle both ways, one switch per press, font swaps, choice persisted.
- [x] Runtime-composed text with agreement: title subtitle `Histories of X and Y` -> `Истории корыстолюбия и усердия` (genitive; screen dump).
- [x] Version mismatch: test build (`cargo build --features mismatch_test`) logged the reason, installed no hooks, game stayed up.
- [x] Install/uninstall: folder returns to the pristine snapshot; installer refuses while the game runs.
- [x] Smoke test of the merged dictionary on the world creation screen in both languages (dump).

## Coverage
Source list: 26,170 English strings (dfint `hardcoded_steam` msgids present in this exe; `build/en_source.tsv`, rebuilt by `tools/extract_en.py`): 6,840 labels, 3,675 sentences, 455 markup (help/tutorial), 15,200 fragments.
- a. Interface, labels: all 20 batches accepted, 0 lint errors: 5991 translated (1657 rows keep a natural variant in `ru_full`, counting wide rows) + 666 `wide` (English unless the screen has room for `ru_full`) + 64 `frag` + 119 keep/skip = 6840 rows incl. 8 hand-written menu rows, of 6,840 labels.
- a. Interface, sentences: all 15 batches accepted (s001-s015). Markup (help/tutorial, 455): all 4 batches accepted (`data/m1/sm001-004.tsv`): 322 translated, 102 `frag` (help paragraphs split by the game: defect 4), 11 `wide`. Totals over data/m1: 9838 translated, 750 wide, 188 frag, 38 keep, 157 skip; 0 lint errors.
- b. Vocabulary: lexicon = `data/lexicon.tsv` (demo) + `data/lex/l001-l016.tsv` (accepted M2 batches; build_dist concatenates them, the golden test loads them): 3008 nouns (12 forms each), 287 adjectives, 1556 postmodifiers. Raw names (`build/raw_names.tsv` from `tools/extract_raws.py`): 3171/3171 covered. Checked by `tools/check_lex.py` (0 errors; 40 warnings = pymorphy3 not knowing rare or indeclinable words, reviewed by the batch agents). Engine: gender code `p` (pluralia tantum: штаны, ножницы) agrees as plural; golden cases added. Not covered yet: names that come from other raw objects (reactions, buildings, entity words, tissue names, inorganic STATE_NAME for liquid/gas).
- c. Descriptions/log: rule-based. Engine slot kinds added: `unit` ("The X" / arena "X N" Title Case / proper name), `tr` (recursive translation, also of lowercase reuses of capitalized labels). Tables in `tools/gen_patterns.py`: deaths (verb agrees with the noun's gender; proper names get a gender-free noun phrase), attack verbs x part (incl. "X, Y" part of a part) x instrument x wound tails, grips, thoughts ("Name: A.  B." from dictionary fragments). Present tense is used for actions, so the actor's gender is never needed. Verified live in the arena (death lines). Not covered: unit description screen, fortress-mode announcements (no world: generating one was blocked by the permission classifier because it writes to the save folder; the user must allow it or create a world).
- d. Names: policy done (shown as is).
- Not player-verified: any fortress-mode screen. Only main menu, arena menu and world creation were seen in game.

## Width mechanism (done 2026-11-13, replaces "budget evidence")
- Every dictionary row has `ru` (fits the English length) and optionally `ru_full` (natural form). `wide` rows have only `ru_full`.
- The hook draws `ru` (or English for `wide`), then after each draw pass measures the cells to the right of the string in the buffer it was drawn into: free = blank character, no sprite, same background tile as under the text. Drawn + free = the string's budget (minimum over its occurrences). On the next pass `ru_full` is drawn if it is shorter than the budget (one cell stays as a gap). Centered rows (`c`) never grow.
- Verified on the world creation screen: option buttons are 18 cells wide, `High` -> `Высокий`, `Very low` -> `Очень низкий`, `Вымершие существа реального мира` grew; `Подр. режим` stayed short (14 cells available, 15 needed plus gap).
- With `capture=1` the measurements go to `<game>\dfrus\budget.txt` (cells, length of the full form, what ends the field, short, full): this is the width evidence.
- Fact found on the way: the game draws text into two alternating buffers; at `dfhooks_prerender` `gps.screen` already points at the other one. That is why drawing from prerender never showed. `dump`/`layers` dev commands therefore read the previous pass.

## Session 3 (2026-11-14, fortress save "Sparkwound" made by the user)
Save backed up to `work/save_backup_region1`, hashes in `build/save_snap.txt`; every run left via "Выйти не сохраняя".
Fixed, by rule (live-checked unless noted):
- Words of running text are never translated alone: a piece continuing collected text (same row at its end, or next row after a multi-piece row) is not looked up; a lone translated word followed by a piece at its English end is put back in English and joins the text. Running text is translated at its end (next unrelated piece, another layer, or frame end), full wording, re-wrapped. Cause of "человеDuto", "ЗолотSilver", "Удар the earth".
- Tab labels: tabs draw with half-glyph tables (`0x23F14D0..0x23F28D0`, top/bottom per font); the hook loads our font cut 16x32 into them. Live: tabs Cyrillic.
- Text boxes: hook on `0x871C80` (text box set, 35 callers; found from the unit sheet `0x1AB710` -> `0x489610`) translates whole descriptions with markup before the game wraps them. Markup: blocks between [B]/[P]/[R] translated whole, first color kept, [VAR] blocks untouched.
- Engine: `list` slot ("A, B and C" -> "A, B и C"), named tables (`{1:@habit}`, `{1:@attr+}`; dict rows `@table:en`), sentence without period inside patterns, sentence split at single spaces, quoted lines in «», tree sense (trunk@tree after plant adjectives `t`), material phrase ("llama wool trousers" -> "штаны из шерсти ламы").
- Content (Sonnet batches, `docs/BATCH_BRIEF_DESC.md`): attributes, needs (216), habits (322), values (234), trait gap t003/t004, prefstrings (516); generators `tools/gen_desc.py` -> `data/m1/sd_desc.tsv` + `data/patterns_desc.tsv`. Calendar, skill levels, age, unit list names, world-generation lines in `tools/gen_patterns.py`.
- Raws extractor: creature/plant materials, gems (IS_GEM), PREFSTRING -> lexicon batches l019-l021.
- Exe strings missing from dfint's list (`tools/exe_gap.py`): 2027 UI strings -> batches work/m1g (labels) and work/m1s (sentences).
Live 2026-11-14 ~06:20: character tab fully Russian (attributes, traits, conflicts, habits, lifestyle), tabs Cyrillic, dates, unit list. Save folder identical to the snapshot after every run (0 hash differences). Hardcoded item nouns l022 added.
Next: preferences tab still English (list items missing: some materials, "<plant> fabric", item plurals now in l022 — re-probe with build/capture_fort3.txt); thoughts tab; announcements; settings "Range"; centered buttons ("Done", "No").
Open: settings rows "Range: N to M", buttons "No"/"Done" wide (centered buttons are never measured); "Cat" header; legends lines; announcements in fortress not yet seen.

## Open defects
11. RESOLVED 2026-11-14 (210 readable kept and listed in STYLE.md, 52 rewritten/unified, 39 made wide). Was: 310 uses (192 distinct) of abbreviations outside the STYLE list in label rows (e.g. "Тропич. кустарник", "Неизв. книга"): list in `docs/recon/abbr_audit.txt`. Most are readable; demoting all to `wide` would show English in tight fields. Needs a per-row decision (keep readable ones, add them to STYLE; rewrite cryptic ones).
0. FIXED 2026-11-14: in any map view (arena, and so also fortress) all text turned into sprites in Russian mode: the game rebuilds its texture list on world/arena load and reuses the slots of our Cyrillic glyphs. The hook now detects it (surface behind our 'A' changed, texture count settled) and reloads the fonts; checked by pixel hash (`dev fontcheck`). Not yet seen on screen (display was off).
1. Language label after toggle: present in the screen text dump in the arena ("Язык: русский (Ctrl+F9)"), pixels not seen. README claims the label appears: correct the README if it does not.
2. Translation quality without screen context: weak picks seen in game (`Mineral occurrence` -> `Залежь минерала`, `Extinct` -> `Вымер`). Needs a per-screen review pass with dumps.
3. (fixed 2026-11-13: normalization pass over 001-020, 165 rows; ice track rows -> wide `Ледяные рельсы`) Consistency across batches: recurring patterns were fixed in `docs/STYLE.md` only from batch 014 on. Batches 001-013 mix variants (`State feelings of X`: 166 `Выразить`, about 60 `Сказать о`/`Заявить`; compass letters `(EW)` vs `(СЮЗ)`; minecart `Track` as `рельс`/`путь`). Needs one normalization pass (Sonnet, input: rows matching the patterns).
4. FIXED (mechanism) 2026-11-14: the hook joins pieces the game drew separately (same x on the next row, or starting where the previous piece ended), translates the whole and re-wraps it into the same box; extra rows only if blank, else English stays. Verified live: arena tooltip, quit dialog, settings ranges. Whole texts come from the dictionary: `tools/make_paragraphs.py` rebuilds them from exe-adjacent pieces (batch sp001: 40 paragraphs). Help/tutorial paragraphs with color tags lose their colors (keys are tag-free). Earlier note: tooltips arrive already wrapped, one line per call ("Create a creature to " + "place in the arena."). Fix needs a hook before the game's wrapping. Text wrapped by the game before `addst` (help, tutorial, long descriptions, announcements) is not handled. Capture what arrives first; then hook before wrapping.
5. Width mechanism limits: strings that the game centers itself (not flagged `c`) grow to the right only; a string followed by text drawn at the cursor never grows; first appearance shows the short form for one pass.
8. Width mechanism, review of commit 3aac21a: a (overlap), b (freed buffers) and d (unit test) are fixed in 754959c, unit-tested, NOT re-run in the game after the last edit. Open: c. first appearance shows the short form until the next draw pass (roughly 0.1-0.2 s), not seen on screen yet.
9. FIXED 2026-11-14: dev input works without focus (events carry the real window id and a focus-gained event first); `tools/drive.py` clicks screen text by name. Old note: `game.ps1 click` now writes a `click x y` dev command (import hook on SDL_GetMouseState + pushed SDL button events). It did not work in its first run (the game stayed on the main menu, no error in the log): debug it in the final game session. `git show 6d1bb14:tools/game.ps1` has the old OS-level click, which works only when the game window can take the foreground (user away). `pshot` (PrintWindow) works in the background and showed the Russian main menu correctly.
10. Sentences flagged `frag` with note "gender" (about 20 so far) need the speaker's gender from the game: M3 work.
6. Not tested: DFHack running together, classic ASCII mode, the 10x12 and 16x16 fonts, UI scales other than the default, any fortress-mode screen.
7. Batches are translated without knowing which screen a string belongs to; adventure/legends strings are mixed in.

## Next steps (in order)
- Quality tools added: `tools/check_ru.py` (Russian words unknown to pymorphy3: catches typos and wrongly built short forms; run it on every batch: `--cols 1,5` for dictionary files, `--cols 1,2` for trait tables). Lexicon flags (7424) are mostly exotic names: not triaged.
- Game folder: uninstalled 2026-11-14 ~03:30 and checked against `build/snap_pristine.json` (only the game's own errorlog/gamelog differ).
- Session 2 overnight state: arena, main menu, settings (all tabs), world-creation screen and quit dialog checked in Russian via screen dumps; ponytail review of the hook done and its 4 findings fixed. Blocked: fortress mode (needs a world; generating one writes to the save folder and was refused by the permission classifier: the user must create a world or allow it).
0. User rule (2026-11-13): fix the rule that produced an error, not the row. First application: compose derived names in the engine instead of storing them: "giant X" = modifier a/giant + base noun (already supported by parse_np), "X man/woman" and young/caste names = base noun in the genitive after a head noun (needs a small engine rule); then delete the ~1500 stored derived rows and add golden cases per rule. Any new defect class gets a check in check.py/check_lex.py.
1. M2 extension (optional): tissue/material state names (liquid, gas, powder), creature CASTE adjectives used in products; run `tools/extract_raws.py` with more tokens, then `tools/make_lex_batches.py`.
2. Known lexicon limit: one English key = one entry, so "pike" (weapon, пика) and the fish "pike" share one row (the weapon wins). Review items found by sampling (consistency passes done for plants and creatures; giant young-animal rows in l010 fixed to "детёныш гигантского X"): agent-chosen terms for obscure words (пелит for mudstone, дральта, гримлинг, кротолюд, ночекрыл).
3. M3: patterns from captured fragments (the lexicon now covers the noun phrases they need). Recon `docs/recon/m3_fragments.md`: fragment families and 15 candidate patterns (inferred, unverified). Finding: the exe fragments hold almost no combat text (~33 rows), so combat verbs probably come from raws (creature ATTACK verbs, material/tissue names) and must be captured in game first.
4. One game session: defect 4 first (how wrapped text arrives), then fortress-mode screens, label, DFHack, ASCII mode. Record findings as `data/review/<screen>.tsv` and apply with `tools/review.py`.

## How to test in the real game
`powershell -File tools\redeploy.ps1` installs `build\dist` with dev+capture and starts the game. Then:
`tools\game.ps1 cmd "dump x.txt"` (screen text to `<game>\dfrus\x.txt`), `cmd "layers x.txt"` (sprite layers per cell), `cmd "key 40000042 40"` (Ctrl+F9), `click <x> <y>` (window pixels; cell = 2560/182 by 1440/68 px on this screen; menu items: `Создать новый мир` 1264,793, `Арена испытаний` 1264,856), `shot <png>`, `stop`.
`<game>\dfrus\capture.txt` lists untranslated strings seen, `budget.txt` the measured widths. Always finish with `<game>\dfrus\uninstall.ps1`.
Chain the whole run in one shell command (build, redeploy, click, dump, copy files to `build\`, print): each separate step costs a lead turn.

## Key addresses (53.17, RVA)
`addst 0xAF3400`, `addst_top 0xAF34E0`, `addst_flag 0xAF3310`, `addchar 0xBC7C0`, `gps 0x266C870`, `load_multi_pdim 0x1335CE0`, `enabler.textures 0x23B2A58`, font glyph tables `0x23EFCD0 / 0x23F00D0 / 0x23F04D0`. More in `docs/recon/web.md`.
`graphicst` offsets (field order from df-structures `df.g_src.graphics.xml`, checked against the three known ones): `screenx 0x84`, `screeny 0x88`, `screen 0x1E0`, `screentexpos 0x1F0`, `_lower 0x1F8`, `_anchored 0x200`, `screen_top 0x228`, `screentexpos_top_lower 0x238`, `_top_anchored 0x240`, `screentexpos_top 0x248`, `dimx 0x710`, `dimy 0x714`.

## Session 4 (2026-11-14, short)

User decisions on the debatable points: all wording stays (prefs colon list, skill levels, «Возраст:», months, capitalized professions, Latin names, conflict wording). Module fixes asked: partial paragraphs, colors, polysemy.

- Paragraphs: a sentence with no translation stays English, the rest is translated; the English sentence goes to capture.txt (Translator.misses). Was: whole paragraph English.
- Colors: a block with several [C:] tags keeps each color. Sentence-aligned segments are translated one by one; a color starting at but/yet/though/although/and inside a sentence goes back before но/хотя/и.
- Materials: 13 raws materials had only an adjective (iron, steel, copper...): nouns in data/lex/l023.tsv. Preferences paragraph now fully Russian.
- Polysemy: creature names that collide with other raws words: only pike (cardinal, sponge are the same word in Russian). `noun@animal` sense used when the word names a material (pike leather -> из щуки). "diamond" in gems now алмаз.
- Open: "{np} for their" prefs do not use the animal sense (pikes -> пики); "He likes to brawl, though he dislikes ..." conflict lines miss; female trait forms rule in gen_traits still not done; fortress announcements and thoughts tab not checked live.
- Tabs: Health -> «Раны», Rooms -> «Покои» (dict.tsv; the tab is only as wide as the English word, «Здоровье»/«Комнаты» do not fit).
- Open (user report): tab letters look slightly off. Cause: lib.rs fills the half-glyph tab tables from the plain text font cut in halves, not from the game's own tab font. Fix: keep the game's tab glyphs for Latin and draw only Cyrillic in the tab font's style.
- Tab font fixed (checked live against Ctrl+F9 vanilla): the game draws tab letters unscaled in the middle of a cell twice as tall, cut into top/bottom 8x12 halves. make_font.py now writes tab_<font>.png in that layout and lib.rs loads the half tables from it (was: the plain font cut into 8x6 halves, stretched 2x). Dev command `glyphdump` writes every glyph of the loaded tables to dfrus/glyphs.bin.
- Install note: the game DLL was copied by hand twice this session, so the installer reports it "changed after install" and keeps it; a clean uninstall+install is due.
- Main menu: "Last played", "Delete", "One save", "Active save" still English on the load screen.

## Session 5 (2026-11-14): wiki alignment, thoughts, materials

- Wiki alignment (user: match dfwk.ru and the wiki editor's glossary sheet). Sources saved in work/wiki (sheet.csv, slovar.tsv, emotion.tsv, wood.tsv). data/wiki/*.tsv are lexicon lines in the wiki's terms; tools/apply_wiki.py writes them over the lexicon in place (idempotent). 418 keys: creatures, stones, gems, plants, soils, metals, tallow/greaves/leggings/rope reed. Wiki errors kept ours and listed in data/wiki/NOTES.txt (lead «Свинет», giant ibex = hyena, swan = goose, ...). 63 skills/professions and the translator glossary/emotions in data/dict.tsv (wiki full term as ru_full where the English field is narrow). Colors: data/desc/colors_wiki.tsv (wood table names) for the color table; color-only adjectives in data/wiki/colors_adj.tsv.
- Tabs keep the English width (checked live): Health=Раны, Rooms=Комн. (editor: «Покои» wrong), Labor stays Труд («Обязанности» does not fit). Load screen: Посл. игра / 1 сохр. / Убрать / Активное. Top bar: Pop=Нас., Plant=Раст.
- Installer: replaces its own dfhooks_dfrus.dll instead of backing it up as a foreign file (scripts/install.ps1).
- Engine: female trait keys by a he->she rule (gen_traits); bare creature word with an @animal sense is the animal (pikes -> щуки); material from a creature is a plain genitive (шерсть овцы), material + adjectives before a thing (alpaca wool left glove); title-case names (Willow Sapling); a colored word inside a sentence keeps its color (found by its translation).
- Raws extractor bug: [BODY_DETAIL_PLAN:...] inside a creature ended the creature, so creature materials after it were lost (126: wool, milks, cheeses, venoms). tools/gen_materials.py builds them by rule (head declines + creature genitive).
- Thoughts tab: tools/gen_thoughts.py from data/thoughts (emotions = wiki names in the accusative, 221 DFHack captions from df-structures df.personality.xml + game-composed ones). «Он испытал любовь, увлёкшись новым романом.» Checked live. Memories (remembering / dwelling upon / reliving) in progress: need the accusative noun form per circumstance.
- Live runs on the user's save region1 with the game unpaused for a few in-game weeks: autosave is SEMIANNUAL, far away; the save snapshot matched after every run. A copied save folder is not listed by the game (it identifies saves by content), so the copy was deleted.
- Later in session 5: thoughts complete for what the fortress showed (felt/feels/was/is, didn't feel anything, memories remembering/dwelling upon/reliving keyed with and without the caption's preposition, passing personality changes «Сейчас в нём больше уверенности в себе», data/thoughts/facets.tsv). Colors inside thoughts kept.
- Workshop reactions (163, data/m1/sr_reactions.tsv), fortress panel labels fitted to width, settings rows, squad and alert hints, contaminants (coating/spatter... of X), Ore of X / X nuggets, columns in one string, lists cut with "...", comma lists, label slots retried with a colon.
- Running text: a lowercase piece one row down continues wrapped text; a row translated on its own goes back to English when lowercase text continues it.
- Quality: check_lex had been run without files (checked nothing); now runs in build_dist on all lexicon files, also checks plural keys against the raws and the spelling rule «no ы after к/г/х/ж/ш/ч/щ» (61 batch forms fixed). Wiki batch used gender "p" alone (brief error) -> pi.
- Open: 73 speech fragments that take names (I saw / I was reunited with ...: patterns when they show up); "spatter of mud" (mud); legends/adventure not checked; the wiki's own errors are listed in data/wiki/NOTES.txt (to pass to the wiki editor), wiki «Mortification = омертвение» kept as the wiki has it.
- Game left closed, latest build installed, config back to lang=ru (dev/capture off). Save region1 matched the snapshot after every run.

## User decisions after session 5 survey (2026-11-14)
- Do NOT launch the game until the user says so.
- Tabs Labor / Rooms: the user wants the full wiki words («Обязанности», «Помещения»); widen the tabs. Recon: unit sheet tab labels are drawn in func 0x150630-0x1a1864 (huge switch), e.g. "Rooms" string 0x161a424 used at 0x1610b3, "Health" at 0x161017; each label: std::string ctor 0x69780, then addst_flag 0xaf3310 with gps = rip+0x250b827, flag from [rsp+0x31c]. The tab frame width is computed elsewhere (probably from the English length): find it and feed it the Russian length, or translate the label before that point.
- Emotions: DONE (1fba938). User: one word per emotion, chosen by meaning; mapping in data/thoughts/NOTES.txt (Terror=смертельный страх, Anger=злость, Happiness=счастье, Loathing=омерзение, ...).
- Mortification: DONE (7709dc5), approved by the user: «жгучий стыд» (strongest of the shame family by stress divider: Embarrassment 8, Shame 4, Mortification 2). Rejected: скорбь (= grief), позор (an event, not a feeling), выгорание/омертвение (= Emptiness).

## Session 6 (2026-11-14 ~16:45, live checks allowed again by the user)
Fortress Sparkwound, quit without saving every run; save region1 matched the snapshot at the end (0 of 731 differ). Game left closed, latest build installed, config lang=ru.
Fixed by rule (all seen live):
- Lowercase reuse of a capitalized label: "expedition leader" under the name -> «глава экспедиции».
- Name and translated slots never span a sentence break (preferences: a work title swallowed the next sentences: «зрелище «The Taupe Poet. When possible, ...»»).
- Joined running text that does not fit falls back to row-by-row translation (name above its title).
- A row starting with a digit continues wrapped text ("3-wide path to the depot.").
- Width: no one-cell gap is kept before a button edge or the screen edge (Door -> Дверь fits 5 cells).
- Trailing spaces matched without and kept; age line with the sex symbol (CP437 11/12).
- Data: Hotkey -> Кнопка, Social -> Общен., Gem window short form, Screw Press, Soap Maker's Workshop (only [NAME:] in vanilla_buildings), mood lines (I'm doing / I feel / I've been / Everything's + alright/fine/well), work order hints translated row by row (the game draws each row as its own string; the join mechanism covers addst only, not addst_flag).
- Build: PowerShell scripts read as utf-8-sig (a source BOM was doubled; installer printed parse errors).
Seen Russian: thoughts (Recent thoughts), preferences, traits, build menu (all categories), work orders, nobles, justice, top bar. New emotion words not seen (none occurred in the few game days).
Open: "Open the citizen [u]" style hotkey hint pieces (only in capture, screen looks Russian); running-text join for addst_flag draws; tabs «Обязанности»/«Помещения» widening.

## Plan from the user (2026-11-14, session 6): everything must be finished
Live checks allowed after coding; translate everything (names, artifacts, titles excepted). Work at maximum; the weekly limit is not a reason to stop.
1. Every window of interaction with the game, live: build interface (placement, materials), burrows, squads/garrisons, nobles and administrators, caravans/trade, diplomacy, tavern/locations, stockpile menu, workshop menus, manager work orders, justice, world screen.
2. Generated texts: guild and religion names and their descriptions, musical instruments, songs (poetic forms), dances (dance forms), music forms; tavern menus.
3. Combat logs and announcements in fortress mode.
4. Tabs Labor/Rooms widened for «Обязанности»/«Помещения».
5. Then M4 (legends, adventure) per the main plan.
Method: open each window with the dev harness (drive.py), read capture.txt and the screen dump, fix the rule that produced English, rebuild, re-check; quit without saving, compare the save with build/save_snap.txt.
Session 6, part 2: running text now joins pieces from all three draw functions (help popups "?" were translated word by word: now whole); tagged help sentences also looked up without tags (colors lost in popups); two-row icon labels joined (stockpile: Изделия, Слитки и блоки); 1719 short forms for wide rows (docs/BATCH_BRIEF_SHORT.md, 14 rows with nothing readable stay wide); tools/sweep.py opens windows and lists English. Seen Russian: nobles + popup, stockpile window, all info tabs, labor subtabs, build menu, center toolbar tools. Not reachable in this save: workshops (no materials), tavern, caravans, diplomacy, art forms (need a second world for legends mode: ask the user).
Session 6, part 3: top bar Население (flag r, grows left) / Питьё / Растения (centered) / " Иное" (shifted one cell); ALERT kept (badge 6 cells, ТРЕВОГА 7; font size is per cell, cannot shrink one string). Help: 446 sentence rows (data/m1/sh001.tsv, docs/BATCH_BRIEF_HELP.md) from all help blocks of the exe (0x161b000-0x1631000, 0x1657000-0x165e000, ...); Trade guide seen fully Russian. World screen: popup, buttons, civilizations Russian; open: generated religious titles ("elf ancient of chaos", "chaos adept") come from world generation, not exe/raws; site clicks show nothing (hover needed). Probe of an artificial glued string (labels joined by colons) ran for minutes: pattern search on long colon chains is exponential (not seen in game).

## Session 6, part 4: legends (test world region2 "The Dimension of Soul", made by the hook session)
- Fixed: legends text came word by word with a justification byte that has garbage above the low bits (0x30/0x70/0xf0): `align = just & 0x0f` (lib.rs). Before, single words were translated in place ("кобольдStlunker"). Dev command `trace N` logs draw calls.
- Titles cut to a field ("Historical f..."): the dictionary entry they start; the recently shown one when several.
- `data/patterns_legends.tsv` from `work/gen_legends.py` (Sonnet, docs/BATCH_BRIEF_LEGENDS.md): 282/558 sentences (`work/legends_in.txt`). Missing lexicon: forgotten beast, wicked troll, gorlak, titans, professions (criminal, ranger, miner, hunter, bard, animal dissector...), positions (baron, captain of the guard...). Seen live: one row clipped ("Artifac  ."), "a large green glass gem" not parsed, feminine positions with a masculine species.
- Forgotten beasts, titans, angels, experiments, divine names are generated by Lua: `data/vanilla/vanilla_procedural/scripts/generators/` (creatures.lua: NAME "forgotten beast", titans "<subregion> titan"; creatures/shared_info.lua: description pieces " It has a ...", post_mat_adj "composed of salt", "Beware its fire!"; divine.lua: 63 phrases). ~500 English literals in all: read-only source for patterns of creature descriptions ("A great wolf composed of solid salt. It has large mandibles... Beware its poisonous gas!"). Next: extract them with a script, write description patterns + lexicon words.

## Session 6, part 5 (2026-11-14 evening)
- Engine: legends words joined (just & 0x0f); colors kept in joined text (names keep theirs); indented first rows; list rows not joined (row ending ")" or a number before a capital); race + person apposition (эльф-адепт хаоса); speed: literal prefilter + per-line slot memo + 250 ms limit (worst golden line 10 s -> <50 ms); catch-alls only in data/patterns_last.tsv (test).
- Generated texts from formulas: art forms (1248/1258 samples), beasts (328/328), items/food (315/315), mythical titles (l027_mythical), legends events (~6000 patterns, 500/558), site types (l029), titles (l030).
- Live legends tour (test world region2): 453 Russian lines, 19 English (mostly names, "X the dwarf, b. d., three kills", wrapped tails), 5 mixed ("The artwork relates to...", "captain of the guard" split).
- Open: 13 short wide rows (Dyer, Glazer...: field width), "костяной ящик альпаки" (bone items), experiment/angel sentences, "The artwork relates to", engravings in a fortress (not seen live), adventure mode.

## Session 6 part 6 (2026-11-15): names, books, declension
- Names by formula (docs/NAMING.md): glosses rebuilt from language_words.txt (data/names_ru.tsv -> tools/gen_names.py -> data/names.tsv, hook/src/names.rs). Final user decision: native names of ALL races in Cyrillic; nicknames translated, every word capitalized; titles in «» quotes.
- Declension (therules.ru): native names by ending, lone adjective epithets agree, noun nicknames stay, quoted titles decline. Case comes from the Russian words before the slot (text.rs `case_before`) or the race noun before the name.
- Book titles: data/patterns_books.tsv from vanilla_text/text_book_*.txt (tools/gen_books.py), `name` slot with cases and agreement, 811 book topics (data/names_topics.tsv), phrase generator tables (data/m1/sb_books.tsv), bare titles only in name slots (flag T).
- List rows "male/female X" -> "X (м)/(ж)".
- Open: Dark Pits / Dark Fortress site types; awkward name words ("-ость" abstracts, odd verbal nouns) to review in data/names_ru.tsv; lone epithet gender (masculine default); women's consonant names decline (sex unknown); "молить «Пышный»" verbs with animate objects; live check of declension and books in game not done yet.

## Session 6 part 7 (2026-11-15): live legends + world generation
Fixed by rule (all committed, tests 16/16, legends_in probe 505 -> 516 of 558):
- Name words: abstract/verbal noun heads must be dictionary words (check_names.py; 234 rows redone); possessive modifiers (третий, паучий); female_line (she/her/female/woman and no man) -> feminine epithet, consonant names stay.
- Legends lists: alignment measured from where the game drew the text (justification byte is garbage there: Dark j4, " " j1, Fortress j8) -> Тёмная крепость, Тёмные ямы (verified live); doubled trail rows not two_row_label; cut trail names from recent_lines; date column ум. N.
- Names: "X in/at Y" and "X of The Y" split; theft + ordinals (names_extra.tsv); quoted titles decline with their apposition (Отцами удара, величайшей войной).
- Persons: person() = race + name in one slot, kinship ("the wife of the bleak creature X", l031_kin.tsv), person_variants (Kind::Person) derived from "the {np} {unit}" patterns, loaded after all patterns.
- case_before: verbal nouns in any case, из-за, governing nouns (врагом, разгром, кража...).
- Books: X-bound codex, titles in unit slots, title-case variants, quotes inside a line, "The written portion consists of ..." (@wform).
- Kill lists by number-word tables (@numw/@numl). Minerals row: "Залежи: железа, золота, ..." (material_run).
- l032_people.tsv: law-giver, chancellor, necromancer, treasurer, high priest(ess), fiend, demon, vampire... (not yet checked live).
Open (world generation screen, work/worldgen_capture.txt):
- status pieces: ", year N", "Historical figures: ", "   Events: ", "An abridged chronicle (", "Placing caves/civilizations... (N)", "Running rivers...", "Forming lakes", "Creating " + ? + " and minerals..." (trace the middle piece on the next generation)
- map panel labels: Temperature:, Trees:, Surroundings:, Brook:, Stream:; hint "To recenter, press wasd or hold+drag the middle mouse button."
- chronicle: "constructed X for Y" (13 time prefixes), "lizard fiend" race composition, "the forgotten beast X the Submerged Hollow-Shadows" (hyphen epithet); game quotes around our quotes ("«Пурпурные клоаки»")
- "Taksmo Ögthiso" stayed Latin in the figure list (offline it translates; not reproduced live)
- book subjects ("It concerns ...", "The writing ..."), "flying squirrel man" race, "Ритуал прошёл в" case

## Session 6 part 8 (2026-11-15): world generation chronicle and map panel
- Chronicle: the game fills a markup text box (0xd69ba0, 186 callers; 0xf67700 picks the event, wraps at 78) with
  "In 63, [LPAGE:HF:..]the dwarf X[/LPAGE] became ...[R]". Hooked like text_box_set; markup_tags now knows [/LPAGE].
  Live: whole sentences in Russian.
- Dev trace logs the game's call sites (win::exe_callers). Join rule (helper session): a capitalized row from a call
  site new to the paragraph is a separate label; just=3 left. Live: panel rows separate.
- Patterns: constructed X (for Y), defeated+destroyed, founded by a person (free-slot "founded" moved to LAST);
  longest noun phrase first in np slots (lizard fiend, дьявол-бизон Варосп; legends probe: ~15 lines better);
  being of a place (титан холма), name after the genitive; positions chief advisor/housekeeper, high executioner.
- Known, open:
  - "Слой флюсаеди": on a tile where the minerals row is too long to grow right, flush wraps it onto the row below,
    which is blank at flush time; the game then draws "Flux stone layer" there. Result flips between frames (blank
    check reads the live buffer mid-frame). Fix candidates: defer flush to prerender, or never borrow rows below a
    one-row label. Brief: work/briefs/flush_overlap.md.
  - "most exalted {word}" religious positions (savant, gloss: language words), "brush titan" (brush = кустарник
    sense), "{name} the Lush" with "struck down by a dwarf"; status pieces ", year N", "Historical figures:",
    "Creating"/"Forming lakes" + " and minerals...", "To recenter..." (data row has an empty key slot),
    Temperature:/Trees:/Surroundings:/Brook:/Stream:, loading screen "Vanilla Materials" (module names, caller e1131a).
- The Opus helper session is for emergencies only (10x cost).
- User screenshots 2026-11-16 (fortress + legends), by cause:
  1. Ctrl+F9 to English: text boxes translated at set time (text_box_set/markup_box_set) keep Russian bytes and
     show as CP437 garbage (tutorial "Building (5 of 8)", "Information sheets"). The original must stay readable.
     FIXED 2026-11-16: a box keeps the bytes it was given and the toggle only swapped the font. Now every box set is
     recorded (English texts in order + the box's piece pointers); Ctrl+F9 sets a flag and the next prerender (the
     thread that fills and draws boxes; the toggle may come from the SDL event thread) clears each live box with the
     game's own clear (text box 0x14f9d0, markup box 0xe4e00), sets it again in the new language and re-wraps markup
     boxes to their old width (0xd69970). Live = same pieces as after our last set, and the vector buffer and every
     piece are live heap blocks (HeapValidate): closed sheets are skipped (seen: 0 of 5). Verified live: unit sheet
     Personality text switches both ways, re-wrapped; a markup box (create-world intro) refilled without errors
     but is not drawn there, so its look is not seen. Tutorial boxes not checked live (no tutorial in region1).
  2. Creature words alone missing: devil, monster, brute (гиена devil Amxu, геккон monster Nisa, ящерица brute).
  3. Book/artifact titles: "About the Abbot" -> "Абоут Те Аббот" (English title taken for a native name: worse
     than none); "Fact Or Fiction?", "For Students", hyphen epithet "Oblivion-Subtlety"; "It concerns...",
     "The writing is...".
  4. Religious positions "most high dell/sacred thunder/exalted savant" (most + language word).
  5. Tutorial: titles "Camera controls (1 of 8)", "Room completed (0 of 20)", single sentences in boxes;
     "Склад ы" (Stockpile + colored s); intro "A Dwarven Outpost: You have arrived" half English.
  6. Workshop jobs "Make bed", "Make wooden armor stand"... half English (Make {item} pattern gaps);
     "[Requires Window]"; "Продукес:" (Produces: transliterated!); «Требование» quoted.
  7. Clothing "платье свинохвоста" -> should be "из свинохвоста"? (pig tail fiber = material: из); turtles/fish
     unnamed; "rotten raw salmon"; "Rough-hewn Limestone Wall"; "Wood Stockpile #2", "100% occupied";
     "Shields/bucklers", "Small live animals", "Tanned hides"; "Five days' travel", "The Human Castle Of X",
     "Кивилизатион:" (Civilization: transliterated!); "Детей нет / to do your chores."; dates "26th Granite, 154";
     personality line "She holds her breath when she's nervous"; dog "Бродячая собака (ручная)".
  8. Tile hover (second batch): "Rough-hewn Limestone Wall", "Damp Silt Loam Wall", "Stagnant water [7/7]" stay
     English (wall/water status = formula: {state} {material} Wall); BUG: a soil wall became "Залежи: ила, жирной
     глины. Стена" — material_run takes soil words as a mineral list (needs >=2 minerals AND no trailing noun);
     plant hover "ореховые ветви, листья грецкого ореха, ..." runs past the panel edge.
  9. Tooltips English: zone help (squads/barracks, pit/pond), "Recenter on the deepest discovered area...",
     "to paint the zone.", "Select a squad or squad member...", sometimes half (Russian top, English bottom).
  10. Typing Cyrillic into search fields gives garbage ("ауаМбâбê") — input side, later.
  11. Exit dialogs (third batch): "Точно уйти на покой? Мир сохранится, но you will need to unretire the fort...",
      "Точно выйти? The fort will be saved but you will need to reclaim...", "Как назвать это руководство save?
      It will never be overwritten..." (manual save; "руководство" = wrong sense of "manual": ручное сохранение).
      Root cause likely: sentences split across a wrap, first half matched alone.
      ROOT CAUSE (2026-11-16): the game draws these dialogs as fixed rows, one exe string each ("Really quit?  The fort
      will be saved but" / "you will need to reclaim the fort to play" / "here again."); the hook joins the rows, but
      the dictionary had only row-sized pieces, so the whole missed and the row fallback left rows 2-3 English.
      make_paragraphs.py found wholes by neighbouring strings in the string table and missed these. New
      tools/exe_dialogs.py finds them by code flow (string literal -> ctor -> addst*, consecutive in one function, the
      next row lowercase): 29 wholes, 19 were missing -> data/m1/sp002.tsv. Verified live: zone hint fully Russian.
      Not covered: "Детей нет / to do your chores.", tutorial and tooltip halves (other sources: check each).
      Dictionary senses seen: "Restraint" -> Выдержка (furniture: оковы), "Tomb" -> Гроб (гробница). Hover: "(sweet pod seeds Bag
      (giant cave toad leather))", "Sparse ryegrass", "костыль гоблошляпника" (crutch? check sense), "нить свинохвоста".
- Seen 2026-11-16 while testing the toggle: "Created By", "Audio Director", "Music By" (About) English; save list
  "Fortress" English; fortress "ALERT" English; nickname "Stirredfurnace" untranslated; "Возраст: 39," trailing comma;
  game title translated two ways ("Истории алчности и упорства" in About vs "Истории корыстолюбия и решимости" in
  menus). Create-world screen: dev clicks no longer register after the intro (the markup intro text is set but not
  drawn): a popup may hold the input; world generation could not be started by the driver this time.

## Session 6 part 9 (2026-11-16): playtest fixes
Done (each with a test or a live check; legends probe 515/558 unchanged throughout):
- Ctrl+F9 refills text boxes (95d6031), see finding 1 above.
- Multi-row hardcoded dialogs by code flow: tools/exe_dialogs.py, data/m1/sp002.tsv (dfe5e87).
- English words are never made-up names: words the dictionary uses in lowercase (names.english) are rejected by
  native_word and the unit slot (cd3b35c). "Produces: bars" -> "Производит: слитки".
- Deposits list = whole line, no soil compounds (b6c3a79). Tile names by formula: lexicon l034_tiles, water depth
  patterns (494a059).
- Beings shaped like animals: дьявол-гиена (Np.like), civilized races keep race order (3b2e230).
- Formulas: date with year, travel time (number words), "(N of M)", "N% occupied", "[Requires X]", "Make {item}"
  (67ad424); positions "most {superlative} {word}" with a {word} slot (6ff973a); site labels from the code
  ("[dark] {race} {type}", 0xe15c46/0x10e4760, e4ac848); stockpile names from 0x570330 (5582ae5).
- raw/rotten food prefixes, salmon = лосось; credits headings (data/credits.txt), stockpile categories.
- Plant material: a thing made of a plant takes из (платье из свинохвоста), plant parts keep the genitive
  (tools/plant_parts.py, lexicon p rows, g rows marked t by mark_plants.py) (ce2bfa0).
- Build was broken since 494a059 (check_lex: duplicate 'dense', then the new row shapes) and hidden by
  build output piped to /dev/null: fixed in 0700fe0. Always read the last build line.
- A letterless piece starts no running text: save list "…, Крепость" (d267985).
Open:
- "Склад ы": not reproduced (stockpile menu translated); needs the screen where it was seen.
- Tutorial and tooltip halves; "She holds her breath..." personality line (mannerisms, own session card).
- "Возраст: 39," trailing comma (unit sheet, not looked at yet). Nicknames: Урист «Размешанная печь» Ликотбомрек (probe; not seen live).
- World generation could not be started by the driver this time (create-world clicks do not register).

## Session 6 part 10 (2026-11-16)
- Save list name: the game capitalizes ASCII only, so a name starting with an accented letter comes lowercase
  (an accented i, "ibmatoslan" with a CP437 accent; the dwarven word is ibmat): native_word accepts any CP437 letter first. Live:
  "Ибматослан, «Наматывание искры», Крепость" (481ef73). Probe: PROBE_DIST=<dfrus folder> loads the shipped files.
- A material from a creature or plant is one group behind из: "платье из волокна свинохвоста", "мешок из кожи
  гигантской пещерной жабы", "ящик из кости альпаки" (was "костяной ящик альпаки", golden updated) (df4f31b).
- Book titles wrapped over two rows: "The X:" row and the tail row alone (data/m1/sb_book_tails.tsv from
  gen_books.py; one-word tails left out, they are interface words). "{1:name}:" alone took "Master Volume:" for
  a title: the row needs its article. "Artwork" is the personal value ARTWORK (exe 0xdc9c8): Искусство (88b5cdc).
- Game title "Histories of X and Y" is random per launch: different Russian subtitles are expected.

## Playtest 2026-11-16 (user screenshots), open, in this order after the limit reset
1. Unit description (text box): race line "A short, sturdy creature fond of drink and industry." and the whole
   appearance paragraph ("His medium-length beard is neatly combed. His long sideburns are braided...") English.
2. Unit sheet: "Возраст: 49, б" (the next piece "born ..." cut to one letter: width); nickname line
   `"Адил Сироп Разгрома"` in ASCII quotes (want «»); quote "We should all be so lucky as to truly master a skill."
3. Personality: "He is somewhat quarrelsome, and he is bothered by this since he values friendship." (value
   conflict sentence); mannerisms "When he becomes exasperated, he clicks his tongue.", "When he's thinking, his
   body becomes very still." (mannerism card).
4. Embark panel: labels "Temperature:", "Trees:", "Surroundings:" English (values Russian); "Brook: Certainty of
   Confederating"; "Залежи: платины, ка" cut; "Слой флюсанца" (check the word); neighbours "Two thousand",
   "A thousand", "Hostile, three thousand", "Nearest site: 1/2 day's travel west" / "2 days' travel west".
5. Names: group names with a hyphen «The Spotted Dumpling-League», «The Wilted Wealth-Band»; "Rale Çome"
   (Latin, a name starting with Ç); dragon "Sad Ngobslakga Osna Zedan, «Sad Flickerflames the Treasure of Fires»".
6. Art form titles in lists: "Pocket Shaken", "Rednesses Immoral", "Aquamarine Prim" (музыкальное сочинение/стих).
Method for each: find the pieces in the exe (pe.py xref, how they are drawn), probe, fix the rule, test first.

## Session 6 part 11 (2026-11-16): playtest screenshots, measured fixes
Method: measure first (all 1819 names and 160 titles of the legends XML, every string of the exe function behind a
screen via tools/func_strings.py), fix the largest kind, measure again (10k-line regression set unchanged each time).
- Names: adjectives before a compound (The Spotted Dumpling-League); a language word that is also English is a name
  where the game puts one (Rale Çome, goblin Sad), stays English on a line of its own. Frame misses 28 -> 12.
- Patterns ignore letter case on a second pass (title case / capitals only; outermost and titles), dictionary too.
- Art titles: noun + adjective order (Lepers Admired), a title of its own row; misses 19 -> 8 (one-word titles left).
- Embark panel by code (0xe10770, 0x108f990): labels, river name row, neighbours by formula, worldgen pieces;
  mineral list written like the English one and joined over its wrapped row: live, no overlap.
- Creature descriptions from the raws: 980 rows (subagents). Appearance by formula (gen_appearance.py, new
  {N:adj} slot: of=, gender/case, several adjectives, noun= for features after the noun): live, 7/7 dwarves Russian.
- Personality conflict links, mannerisms (lowercase pronoun, own body part), имеет привычку.
Open: nickname line in ASCII quotes (the game draws the quotes apart); one-word art titles alone ("Veils");
"band" sense in group names (лента/банда); "Склад ы" (needs the screen); tutorial halves.

## Session 6, part 12: tutorial, arrival text, book titles
- Method (also in memory): measure the whole corpus, fix the most common error class, measure again.
- "Склад ы": a markup block that is itself a dictionary row now takes the row's own color tags; before, colors were
  matched to words and "Склад" was found inside "Склады". A color that starts mid-sentence no longer paints the
  whole block (text.rs translate_markup).
- Tutorial halves: the game hands the box "...press [KEY:12] or hold the middle mouse button...": the pieces
  between hotkeys translate one by one, keys stay (lib.rs around_keys). Rows for the pieces and missing sentences:
  data/m1/s019_tutorial.tsv. tools/func_strings.py reads whole literals (was cut at 200 bytes) and skips
  references into the middle of one. Tutorial sentences: 48 -> 24 misses (the rest are fragments of the corpus).
  Live: camera page fully Russian.
- Arrival text (exe 0x8cc390) by pattern: party of seven, civilization, "dwarves", the beast, the site
  ("Здесь, в Уббулносиме («Доброта перепрыгивания»), начинается..."): live, fully Russian.
- Book titles: values and races as topics (names_topics.tsv): My Friend Independence -> Мой друг независимость,
  The Goblin: The Definitive Guide -> Гоблин: исчерпывающее руководство. One-word titles in quotes were already
  Russian (Завесы, Мхи); alone on a row they stay (could be an interface word).
- "band": the only names with it in the test world are artifacts, where лента is right; no change without a case
  of a group (measured, reverted).
Open: "Right-clicking ... as well as" + key and the adventure-mode tutorial pieces (" to view your log.") need the
text the game builds; the stockpile tutorial page was checked by probe, not live.

## Next: food, fish, drinks, books, artifacts (probe of hand-made samples, 2026-11-16)
- Russian already: raw carp -> сырой карп, cod -> треска, carp meat, cow fat, plump helmet roast, carp stew,
  dwarven wine biscuits, dwarven ale/wine/rum/beer, rotten carp, cheese, milk.
- Misses: prepared <creature> <organ> (prepared cow brain), <creature> chops, <creature> bones, preserved <plant>,
  cave wheat flour biscuits; quality marks (-x-, +x+, *x*, ≡x≡, ☼x☼) and stack counts "x [5]" have no rule (check
  live whether the game draws them apart); "cow tallow roast" reads wrong (жаркое из коровы и топлёного жира).
- Item name builder: exe 0xa9c6b0 (raw, fish, prepared meal, preserved, chops, meat). Book description:
  0xcdda40 (It concerns ..., The writing ..., Overall, the prose is ...; Overall rows are in m1). Writing style
  words are not referenced from code directly: find them before writing patterns.
- The tutorial fortress takes no input after the arrival dialog in this run: use the legends mode or a
  non-tutorial embark for live item checks.

## Session 6, part 13: build menu (live, non-tutorial embark driven by drive.py clicks)
- A multi-sentence dictionary row with as many Russian sentences as English ones gives each sentence pair as a row
  too (text.rs load_dict, `sentences`): tooltips the game lays out sentence by sentence (Dyer, hive, farmplot,
  furnaces, kiln, glass) are Russian. 40 sentences of the 23 rows whose counts differ: s020_raw_tooltips.tsv.
- Raw tooltips (building_custom.txt: soap maker, screw press) in s020_raw_tooltips.tsv.
- "wide" rows (no Russian fit the English width, 29: Dyer, Accept, Done, Loom...) showed English: now Russian,
  overflow over the panel edge is accepted (like Ткацкая мастерская).
- Workshop names the game builds "<profession>'s Workshop/Forge/Shop": patterns + data/lex/l038_workshop_owners.tsv
  (Мастерская механика); Metalsmith's Forge -> Кузница. "Click a tile to place the Mechanic's Workshop." live Russian.
Open: embark preparation screen "Враги: Off".

## Session 6, part 14: food, drinks, fish, body parts, creatures (corpus from build/raw_names.tsv)
- Measured per class (misses before): materials 6/883, plants 14/1200, body parts 3/655, creatures 1/2653,
  creature descriptions 0/947, fish 1/400, drinks 3/160, meat and organs 1533/2709. After: only "n/a" and
  "frozen iron man gas" left.
- Meat names follow MEAT_NAME of the material templates: prepared/chopped + creature + organ. Patterns
  "prepared {np}" (drops the word), "chopped {np} liver" -> рубленая печень <gen>, "{np}'s milk"; lexicon
  l039_food.tsv (sweetbread, intestines, fruits); bone/brain/horn plurals fixed in l001.
- Meals: an ingredient table @food (data/m1/sd_food.tsv, 4171 food names from the raws with genitive) used
  before the free np split, fewest ingredients first: "raspberry wine stew" -> рагу из малинового вина,
  "dwarven wine plump helmet roast" -> жаркое из дварфийского вина и толстошлемника (work/gen_items.py).
- Item list wrappers: "X [20]", "(X)", quality marks -x- +x+ *x* ≡x≡ ☼x☼, «x», wear x/X/XX: {1:tr} patterns.
  Live (stocks window): Дварфийский эль [40], (дварфийское вино [5]), Пещерный омар, ♀ [15], кишки
  гигантской белки-летяги; categories Leaves and fruit, Limb/body casts, Musical instruments, Bolt thrower parts.
Open: combat wound messages (exe 0xe6cc0, 128 pieces: "The goblin's left lower arm is broken!").

## Session 6, part 15: books, artifacts, combat (corpus: legends captures, arena gamelog.txt)
- Book description (exe 0xcdda40): knowledge topics (345, exe strings from "inductive reasoning" to "chain drives")
  as dict rows and table @topic, "It concerns X." -> "Тема: X." (nominative, no case work); writing styles (78)
  @wstyle, "The writing X and/yet it Y." -> "Текст X и/, но Y."; site types @stype ("It concerns the hillocks
  Carriedmerchant." -> "Тема: холмы «Перенесённый купец»."); lineage, chapters, Written on the item. All generated by
  work/gen_books.py -> data/m1/s021_books.tsv.
- Artifact descriptions (work/gen_items.py) were already complete: 0 misses on the 300-sentence self-check.
- Combat (tools/gen_patterns.py), arena gamelog (944 distinct lines, names mapped to "the dwarf", "the goblin"):
  17 misses before, 0 after, no English left inside. "and <clause>" endings are a clause of their own
  (the skull splits in gore -> череп разлетается кровавыми брызгами, reflexive verbs need no gender); gouges,
  strangles, "jamming the ribs through the lung" -> вдавливание рёбер в лёгкое; artery/nerve/ligament/tendon
  sentences generated in the game's order (Вскрыта артерия, перерезано много нервов...: левая кисть!).
- Prepositions take the long form before a cluster after a pattern is rendered (text.rs euphony): во второй
  палец, со сжатой, ко всем.
- Not live-checked: books (the only world on this PC has no legends entry in the menu) and the new combat rows;
  the screens themselves were Russian live before (legends book text, combat log line).
Open: book topics that are history events ("It concerns the denial of apprenticeship of X under Y in Z in the
late winter of 22."): the event noun phrases (exe near 24116000: "the murder of", "the rampage of", ...) are a
system of their own.

## Session 6, part 16: legends of a new test world (region5 "Предначертанное измерение": small map, 50 years, maximum civilizations, many sites; made with the user's OK)
- Screenshots of every category: work/shots/1..9 (figures, sites, artifacts, books, regions, underground, civilizations, structures, chronicles).
- New event rows (work/gen_legends.py): demon slabs ("The slab reads"), body part loss (torn off/out, bitten off, gouged out:
  species form "Левая голень человека X оторвана" and bare name form), confront, wander a region, enmity, performance of a
  work, naming after a fight, competitors (2-8 units), attack leaders, Rampage names (ordinal + "буйство") and thefts during
  them ("во время второго буйства дракона X в «Y»"), looting during a Pillaging, claimed from afar, heirloom after a death,
  necromancers learning secrets from a book, ceremonies "The event featured ..." (list of items), "several groups",
  age summary, worldgen progress, "N events".
- Order rules learned: a long literal row must come before a short free-slot row that would take the rest of the sentence
  into its last slot ("{a} left {b}" took "X's left lower leg"; "acquired in X by <O>." took the heirloom tail); the generic
  "In <date>, {tr}" stays first (it reaches the gendered species rows).
- Past tense rule (pv): masculine without -л (воздвиг -> воздвигла, помог, постиг) and reflexive (сразился -> сразилась);
  "воздвиго", "сразилсяа" were in ~10 rows before.
- Night creatures of the Lua generator (creatures.lua: 11 flavor adjectives x 12 names, "hag of shadow"): data/lex/l040_night.tsv
  by work/gen_night.py (pymorphy3): мерзкий человек, унылое чудовище, карга тени. Positions: royal chamberlain, high counselor.
- Book event topics seen: 2 of 18 books ("the start as a dancer of X in Y in 1", "X's attack on Y") -> rows; the rest of the
  ~200 event noun phrase kinds (exe near 24116000) are not written: no samples yet.
- Items: two decoration kinds in one sentence (encrusted ... and studded ...), counted figures in images (two giant otters).
Open:
- FIXED (lib.rs TAIL): the last running-text paragraph of a page stayed English. Evidence: the screen dump (gps buffer) had
  it Russian while the screen showed English, and the buffer pointers at prerender were the same as during the pass, so
  prerender runs after the frame is shown. Now prerender remembers the last paragraph (draw function, x, y, text) and the
  next pass flushes it as soon as it is complete again: from the second frame of a static page on it is Russian
  (shots 10, 11). A paragraph that changes every frame would still stay English on its last row.
- Clipped item type column in the codex list ("Cassiterite-boun...", 16 cells): the full name is never passed to the hook.
- Entity names "X of Y" (Difikribus of Tloglayris), artifact names in "{a:any}" with ": A New Approach".
