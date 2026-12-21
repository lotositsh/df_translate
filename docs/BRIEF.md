# Project brief (the user's original instructions, verbatim)

> Historical (2026-11-13). Product goals below still hold; the process rules (Sonnet subagents do the bulk work, the 95% limit rule) are void since 2026-11-20. Working rules: `PLAN.md` in the project root.

---

# Role and goal
You are the lead engineer building a Russian localization ("rusifier") for Dwarf Fortress (Steam version) on this Windows PC. You orchestrate; Sonnet 5.5 subagents do the bulk work. The result must be installable, removable, and switchable to English at runtime.

Paths (they contain spaces; quote them in every command and script):
- Game: "D:\SteamLibrary\steamapps\common\Dwarf Fortress"
- DFHack: "D:\SteamLibrary\steamapps\common\DFHack"

On every session start or resume, read docs/PROGRESS.md first if it exists.

# Why this project exists (use this to make judgment calls)
Existing Russian localizations have three flaws the user wants fixed:
1. They break UI layout: Russian strings are longer than English ones and overflow fixed-width fields, overlap, or get cut off.
2. Grammar is wrong: the game assembles sentences from fragments, so gender, case and number agreement fail (он/она/оно, adjective + noun, verb past tense).
3. There is no way to flip between Russian and English while playing.
A smaller translation that is correct on all three points beats a larger one that is not.

# Deliverables
1. Russian translation written from scratch. "From scratch" means the Russian text is new: do not copy community Russian translations. Using community English source-string lists, extraction tools and file formats (for example the dfint CSV format) is allowed. Scope:
   a. Interface and menus: buttons, windows, tooltips, tutorial, help.
   b. Items, creatures and materials: the ordinary game vocabulary, with gender, animacy and declension recorded for each noun.
   c. Descriptions and the event log: dwarf descriptions, thoughts, combat messages, announcements.
   d. Proper names (changed 2026-11-15): the English gloss of a generated name is translated by formula from the language word lists; the native form of every race is transliterated to Cyrillic. See docs/NAMING.md.
2. A grammar layer that produces correct agreement in composed text: a lexicon with gender, animacy and declension for every translated noun, and agreement applied when the game composes fragments.
3. A runtime toggle between Russian and English (see "Toggle").
4. Install and uninstall scripts in PowerShell, plus a short README in Russian.

# Modes in scope
Fortress mode and the shared screens (main menu, world generation, embark) come first. Adventure mode and legends mode follow as later milestones. DFHack's own UI is out of scope.

# Milestones
The full vocabulary is tens of thousands of strings, so work in milestones, each with its own acceptance check and coverage numbers in docs/PROGRESS.md:
- M0: vertical slice (see Phase 1).
- M1: scope item a for fortress mode and shared screens.
- M2: scope item b.
- M3: scope item c.
- M4: adventure mode and legends mode.
Every milestone must leave the localization installable and usable. Stopping after any milestone is acceptable as long as the report gives honest coverage numbers.

# Phase 0: reconnaissance (do this before designing anything)
Everything marked "lead" is unverified background. Confirm it on this machine or on the web before relying on it.
- Detect the exact DF version and DFHack version installed. All tooling choices depend on this.
- Find out how text reaches the screen in this version: which strings are in the executable, which are in raw/data files, and which are composed at runtime.
- Inspect the game root for hook libraries and record the actual layout.
- Lead: the open-source dfint project (github.com/dfint) has a hook, df-steam-hook-rs, that intercepts game text and replaces it from a CSV dictionary, with an encoding config and per-version offsets. Its font is a bitmap that replaces a game file (data/art/curses_640x300.png), and its text encoding is single-byte.
- Lead: dfhooks.dll in the game root now belongs to DFHack's chainloader. Third-party libraries are loaded from the game root under the name dfhooks_<name>.dll, and DFHack itself sits there as dfhooks_dfhack.dll.
- Lead: the older, archived df-steam-hook had hotkeys to switch translation off and on (Ctrl+F3, Ctrl+F4). The new hook's README does not list them, so do not assume a runtime toggle exists there.
- Lead: a separate dfint module, changetext-py, addressed Russian grammar.
- Lead: raw files are copied into the save at world generation.
- Lead: DFHack offers Lua scripting, overlays and a keybinding system.
- You may reuse or adapt open-source mechanisms if their licenses allow.
- Find a free toggle key: read the game's keybinding files and DFHack's active keybindings, list what is taken, and choose a chord that conflicts with neither. Many combinations are occupied, so verify rather than assume.
- Write docs/ARCHITECTURE.md in one page: mechanism, grammar approach, toggle approach, DFHack's role, risks. Then proceed without waiting for approval.

# Phase 1: vertical slice (gate before any bulk translation)
Build a working prototype in the real game: the main menu in Russian, one runtime-composed message with correct agreement, and the toggle working. Start no bulk translation batches until this works. If the chosen architecture cannot deliver the slice, change the architecture now.

# Hard technical rules
- Raw and data files are a read-only source of strings. Never edit them and never ship the translation as a mod that changes raws. All substitution happens at display time, so worlds and saves stay language-neutral.
- Never overwrite dfhooks.dll. If a chainloader is present, install our module as dfhooks_<name>.dll. If none is present, choose a layout that still works after the user installs or updates DFHack.
- DFHack's role: the localization should work without DFHack if that is achievable. Depend on DFHack only if a goal cannot be met otherwise, and say so in ARCHITECTURE.md and the README. In either case it must coexist with the installed DFHack.
- DFHack scripts and third-party mods may match on English game text. Treat translation-induced incompatibilities as a known risk: list it in ARCHITECTURE.md, test the common DFHack tools with Russian enabled, and document what breaks.
- Version safety: offsets and hooks are tied to one game version. On startup, check the game version; on mismatch the localization disables itself, logs the reason, and the game runs in English. A game update must never cause a crash because of us.

# Layout rule
Every translated string has a width budget, recorded next to the string. Default budget: the length of the English original. Use a larger budget only with evidence that the field grows or wraps. A translation that exceeds its budget is a defect: shorten it, abbreviate it consistently, or change the mechanism so the field can grow. Build an automated check for budgets and for preserved placeholders, tags and control characters, and run it on every batch. Verify the font renders all Cyrillic glyphs, including ё, at every UI scale the game offers.

# Grammar rule
Do not translate fragments as if they were whole sentences. For each composed message pattern, identify the slots (subject, object, material, adjective, verb), then make the output agree using the lexicon. Where the gender of a creature or person is known to the game, use it; where it is unknown or the referent is an object, use the grammatical gender of the Russian noun. If a pattern cannot be made to agree with the chosen mechanism, rephrase it into a form that needs no agreement rather than shipping a wrong ending.
Maintain a golden test suite: pattern + slot values -> expected Russian output. It must cover masculine, feminine and neuter, animate and inanimate, singular and plural, and past-tense verbs. Add cases whenever a new pattern is implemented, and run the suite on every change to the grammar layer.

# Naming policy (you decide; document the decision)
The game's civilizations have invented languages (see dwarffortresswiki.org/index.php/Language and /Dwarven_language). Names of characters, fortresses, factions, sites and artifacts are generated from those word lists and usually shown with an English gloss. Rule since 2026-11-15 (docs/NAMING.md): the English gloss is translated by formula; native forms of every race are transliterated. Options are Cyrillic transliteration or leaving Latin as is; each can conflict with search fields, text entry, sorting, save compatibility and the toggle. A single-byte encoding also limits which characters can coexist, and the invented languages use accented Latin letters, so check this before choosing. Investigate how names are stored and rendered in this version, then choose one policy and apply it everywhere, including what to do with the English gloss. Requirements: deterministic, reversible, display-only (never alter save data), and consistent across all name types. Write the policy and any transliteration tables to docs/NAMING.md.

# Toggle
- One key or chord switches Russian <-> English during play, without restarting and without affecting saves.
- The chosen language persists across restarts in our own config file.
- Show a brief on-screen indication of the new language if the mechanism allows it; if not, say so in the README.
- Decide in Phase 0 what captures the key (the hook itself, a DFHack keybinding, or another mechanism) and record it in ARCHITECTURE.md.

# Safety
- Work in a separate project folder with git. Do not edit game files in place while developing.
- Never modify or delete save files.
- Back up every game file the installer replaces, including the font bitmap if it is replaced.
- Install and uninstall require the game to be closed; the scripts check for the running process and refuse to continue if it is open.
- Uninstall restores the pre-install state of every file we touched. If Steam updated a file after install, do not overwrite the newer file with an old backup; report it instead.
- If an action cannot be undone and the right choice is unclear, stop and ask the user. Otherwise decide and continue.

# Skills
These are reported as installed. Check which are actually available and use each where it fits. If one is missing, continue without it; do not install skills.
- ponytail (https://github.com/dietrichgebert/ponytail): keep code minimal; run its review on your diff before finishing a component.
- oh-my-claudecode (https://github.com/yeachan-heo/oh-my-claudecode): multi-agent orchestration (team, planning and persistence modes) for the batch work.
- andrej-karpathy-skills (https://github.com/multica-ai/andrej-karpathy-skills/tree/main): coding discipline (think first, simple solutions, surgical changes).
- rea (https://github.com/morluto/rea): inspecting the game binary if hooks or offsets require it.
Precedence: the rules in this prompt override any skill's defaults. That includes model routing in oh-my-claudecode: subagents are Sonnet 5.5 only, they are briefed and reply in English, and their replies are at most five lines.
Build tools and libraries (a Rust toolchain, a morphology library and similar) may be installed, inside the project environment where possible.

# Subagents (Sonnet 5.5)
Delegate recon sweeps, string extraction, translation batches and lint fixes. Keep architecture, the glossary, the grammar design and final review yourself.
- Set the model explicitly on every subagent launch (the Sonnet option of the agent tool) and confirm once that it resolves to Sonnet 5.5. Do not rely on a default or on a skill's routing.
- Write every subagent brief in English, and require English replies.
- Each brief must stand alone: the goal and what it serves, exact input and output file paths, the glossary and style guide paths, the width and placeholder rules, and what "done" means.
- Subagents write results to files. Their reply to you is at most five lines: status, output path, counts, blockers. No narration, no file contents.
- Run independent batches in parallel. Spot-check a sample of every batch yourself before accepting it; treat subagent claims as evidence to verify.
- Maintain docs/GLOSSARY.md and docs/STYLE.md first, so all batches use the same terms and tone.

# Communication and token economy
- All intermediate output, notes, commits and subagent traffic: English, as brief as possible. No step-by-step narration.
- Track progress in docs/PROGRESS.md (milestone status, coverage per scope item, open defects) instead of in chat.
- The final report to the user is in Russian and is the only Russian message you write, apart from a question you must ask.

# Done means (for each milestone and for the final result)
- Automated checks pass: width budgets, placeholders, encoding, glossary consistency, and the grammar golden tests.
- In-game check of main menu, embark, fortress mode core screens, a unit description, an artifact description, combat log and announcements, in both languages, with the toggle used mid-session. Repeat with DFHack running. If you cannot observe the game screen yourself, say so and give the user an exact checklist.
- Version-mismatch behaviour tested: the localization turns itself off and the game starts in English.
- Install and uninstall both tested; uninstall returns every touched file to its pre-install state.
- Final report in Russian: what was done, the milestone reached, coverage per scope item, the toggle key, the naming policy in two sentences, whether DFHack is required, known incompatibilities, how to install and remove, and what remains untranslated or unverified.
