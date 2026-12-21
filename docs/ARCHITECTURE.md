# Architecture (decided in Phase 0, 2026-11-13)

Target: Dwarf Fortress 53.17 Steam win64 (PE timestamp `0x6AEA05A1`), DFHack 53.17-r1. Evidence: `docs/recon/web.md`, `docs/recon/keys.md`.

## Facts this rests on (verified on this machine unless marked)
- All UI text is hardcoded in the exe and drawn through `graphicst::addst` (RVA `0xAF3400`, 6314 call sites), `addst_top` (`0xAF34E0`), `addst_flag` (`0xAF3310`). Found by disassembly; identical to dfint's published 53.17 offsets. Each character is one byte in `gps.screen`, drawn from a 16x16-cell bitmap font (`data/art/curses_640x300.png`, 8x12 cells). No Unicode, no TTF, no native localization.
- The exe loads a library named `dfhooks` from the game folder and calls `dfhooks_init/update/prerender/sdl_event/sdl_loop/shutdown`. DFHack's `dfhooks.dll` is a chainloader (MIT) that loads every `dfhooks_*.dll` / `dfhooks_*.ini` in the game folder. On this PC DFHack is installed but was never launched, so the game folder has no `dfhooks.dll` yet.
- dfint's hook (MIT) translates at string-construction time by exact match. That is why its grammar fails (fragments are translated before the sentence exists) and why its text leaks into game memory and saves. We reuse its ideas and offsets as cross-checks, not its code or its Russian text.

## Mechanism
`dfhooks_dfrus.dll` (Rust, no dependencies), loaded by the chainloader, plus a data folder `dfrus\` next to it.
1. On `dfhooks_init`: find every game function and global by its byte signature in `.text` (`hook/src/sigs.rs`, made by `tools/make_sigs.py` from the 53.17 exe; RIP-relative displacements and relative branch targets are wildcards, so a rebuild with the same code still matches). Each must match exactly once, then the prologue of each hook is checked. Any miss: log which signature, install nothing, game runs in English. The PE timestamp is only logged.
2. Inline-hook the three `addst*` functions. The hook sees the final English string at display time, replaces it, and calls the original. Game memory, raws and saves never contain Russian text.
3. Font: Cyrillic glyphs live in CP437 slots 176-239 (box-drawing and Greek, unused by text in graphics mode), `Ё`/`ё` in 244/245. Accented Latin letters used by generated names (130-164) and quality marks stay intact. Preferred delivery is redirecting the font load to `dfrus\fonts\`; fallback is replacing the PNG with backup (decided in M0 by test).

## Grammar
Translation is per displayed string, in this order: exact dictionary (`dict.tsv`) -> pattern (`patterns.tsv`) -> whole string is a noun phrase -> untouched.
- A pattern is an English template with typed slots (`{1:np}`, `{1:any}`, `{1:num}`). The Russian side asks for forms: `{1:acc}`, `{1?упал|упала|упало|упали}`.
- `lexicon.tsv` holds every noun with gender, animacy and 12 forms, and adjectives by lemma (declined by rule, 6 paradigms). A noun phrase is parsed as adjectives + noun and re-emitted with agreement in the case the template requests.
- Where agreement cannot be decided from the string, the template is written in a form that needs none.
- Golden tests (`tests/golden.tsv`) run the shipped data through the same code (`cargo test`).

## Toggle
Ctrl+F2 (Ctrl+F9 before 2026-11-22; Ctrl+F3 switches combat text alone; free in the game's `interface.txt` and DFHack's keybindings). Captured by the hook itself in `dfhooks_sdl_event`, so it works without DFHack. It flips an atomic flag checked by the `addst` hooks; the choice is saved to `dfrus\config.txt`. A two-second on-screen label is drawn from `dfhooks_prerender`.

## DFHack's role
Not required. Only the MIT chainloader `dfhooks.dll` is needed; the installer adds it only when absent and never overwrites an existing one (DFHack's launcher updates it by itself when it has a newer build). DFHack tools read game memory, which stays English, so they keep working; only tools that scrape the screen see Russian.

## Risks
- Offsets are per game build: a Steam update disables the localization until the table is updated (by design, never a crash).
- Text wrapped by the game before `addst` (help, long descriptions, announcements) arrives line by line. Those paths need a hook before wrapping; capture mode (`capture=1`) records what arrives so each path is handled explicitly. Open until M1/M3.
- Width: callers compute positions from English lengths. Budgets plus re-centering for centered lines; overflow is a lint error.
- Classic ASCII display mode uses the glyph slots we take for Cyrillic: unsupported while installed.
- Search and text-entry fields match English game data, not the Russian shown.
- Two writers of `dfhooks.dll` (us, DFHack, dfint installer) is a known conflict surface; we only create it when missing.

## Width budgets at runtime (added 2026-11-13)
The static budget of a string is the English length; `tools/check.py` enforces it for `ru`. A longer natural
form (`ru_full`) is shown only with evidence from the running game: after each draw pass the hook counts the
free cells to the right of every such string (blank character, no sprite, same background tile as under the
text) and uses the longer form on the next pass if it fits with one cell to spare. The field therefore grows
only where the screen has room at that moment, and falls back to the short form when a neighbour appears.
The game draws into two alternating buffers, so the measurement reads the buffer the string was drawn into
and is skipped after a resize. Details and limits: `docs/PROGRESS.md`.
