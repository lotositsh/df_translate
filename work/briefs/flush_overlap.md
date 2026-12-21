# Brief 2: a translated row spills onto a row the game draws later (DF RU hook)

Same project and rules as work/briefs/join_rows.md (your previous task; the call-site join rule is committed in
76bc592). Read only `flush`, `blank`, `paragraph`/`add`, `display`, `dfhooks_prerender` in hook/src/lib.rs.

## Problem (seen live, world generation map panel, grid 182x68)
Trace of one frame (x,y, text, caller):
```
144,20 [Iron] e1701f   149,20 [Silver] e1701f   156,20 [Copper] e1701f     <- one row, joined (3 pieces)
144,21 [Flux stone layer] e171b3                                            <- the game draws it AFTER row 20
```
Russian for row 20: "Залежи: железа, серебра, меди" (29 cells, English is 18). `flush` may grow a single row
right into blank cells (`blank()` on the live buffer), else it wraps into rows below if those are blank *now*.
Row 21 is still blank when row 20 flushes, so the wrap lands there; then the game draws "Слой флюса" over it:
screen shows "Слой флюсаеди, цинка" (user screenshot). Other frames the same panel shows one clean row
("Залежи: железа, серебра, меди" at x=144..172): the result flips between frames, so the right-hand blank check
also sees leftovers some frames.

## Goal
A translation never uses cells the game fills later in the same frame, and the result is the same every frame.
Find the root cause of the flip first (what is in cells 162..178 of row 20 when the check runs?), then choose the
fix with evidence. Candidates to weigh, not prescriptions: flush deferred to the end of the frame (prerender) so
`blank` sees the finished screen; or rows below a single-row label are never borrowed. Keep legends paragraphs
and the chronicle working (they wrap over several English rows they own).

## Done when
Unit test of the decision as a pure function, seen failing first; full `cargo test --release` green (20 now);
no game launch, no commit; reply in at most 10 lines (root cause + evidence, fix, files/lines, tests, not verified).
Use the skills: no-cape:root-cause-debugging, surgical-changes, writing-meaningful-tests, verify-before-done; ponytail.
lib.rs is CRLF (edit via Python, newline=''). The lead edits data/ and work/gen_legends.py only meanwhile.
