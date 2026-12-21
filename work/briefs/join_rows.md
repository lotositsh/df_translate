# Brief: join only what the game drew as one text (Dwarf Fortress RU hook)

Rust DLL that translates the game's text at draw time (`hook/src/lib.rs`, `hook/src/text.rs`).
Read only the code named below; do not survey the project.

## Problem
The game draws some texts in pieces. The hook joins pieces into one text before translating
(`Para`, `joins`, `continues`, `paragraph`, `flush`, `running_text`, `display` in `hook/src/lib.rs`, ~lines 220-640).
The join rule guesses from text shape (same x one row down, capital letter, "prose end", pieces per row), and
it is wrong in both directions on the world generation screen:

1. **Rows glued that are separate labels** (map panel, one call site per row, all at x=144, just=0):
   ```
   trace 0 144,17 j0 [Shallow Clay]   <e16afa ...>
   trace 0 144,18 j0 [Very deep soil] <e16d50 ...>
   trace 0 144,19 j0 [Light aquifer]  <e16ecb ...>
   trace 0 144,20 j0 [Iron] <e1701f>  (then Gold, Silver... same row)
   next row: [Flux stone layer]
   ```
   Result on screen: "Shallow Clay very deep soil", "...свинца. Слой флюсового камня" (the layer row glued to the
   mineral row). Test `material_rows` in text.rs even expects the glued "Platinum Tin Lead Flux stone layer": that is
   the bug, not the spec.
2. **Pieces of one row not joined** (status line):
   ```
   trace 0 1,6 j3 [Forming lakes] <e11b97 ...>
   trace 0 14,6 j0 [ and minerals...] <e11d10 ...>
   ```
   Screen: "Создание озёр and minerals...". Same for "To recenter, press " + "wasd" (green) + " or hold+drag the
   middle mouse button." (row 61, first piece at x=48, caller e17357).

Constraints that must keep working (verified live earlier, do not regress):
- legends lists: "Dark" + " " + "Fortress" drawn word by word, the justification byte is garbage there
  (measured alignment in `display`); wrapped legends sentences continue on the next row; words of one sentence come
  from different call sites (names via addst_flag, rest via addst).
- `two_row_label` ("Finished" over "Goods").

## A fact the old rule did not have
Dev trace now logs the game's return addresses for each draw (`crate::win::exe_callers(n)` in `hook/src/win.rs`,
RtlCaptureStackBackTrace, RVAs in the exe). Separate labels come from different call sites; a wrapped paragraph's
words come from one drawing loop. Decide with evidence whether a call-site rule (or something else) separates
case 1 from the legends cases; measure its cost if it runs per draw call (thousands per frame). Root cause first,
one hypothesis at a time.

## Done when
- Case 1 rows stay separate, case 2 rows join and translate, legends cases unchanged.
- A unit test for the new rule (pure function over piece records: x, y, just, caller, text), seen failing first.
- `cd hook && CARGO_TARGET_DIR="D:/Claude work place/DF/hook/target_lead" sh ../tools/cargo.sh test --release`
  all green (17 tests now). Fix `material_rows` to the separate-row truth.
- Do not launch the game; the lead verifies live. Do not commit.

## Rules
- `hook/src/lib.rs` has CRLF line endings: edit through a Python script that keeps them (open with newline='').
- Never touch game files, saves, raws, dfhooks.dll.
- Use the installed skills: `no-cape:root-cause-debugging` before changing the rule, `no-cape:surgical-changes`,
  `no-cape:writing-meaningful-tests`, `no-cape:verify-before-done`; ponytail (smallest complete change).
- Reply in English, at most 10 lines: root cause with evidence, the rule chosen, files/lines changed, test result,
  what you could not verify.
