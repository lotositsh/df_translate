# Brief: legends-mode event patterns (M4, Sonnet subagent)

You are writing Russian patterns for the legends mode of a Dwarf Fortress (Steam 53.17) localization. Legends pages list history events as English sentences; the engine matches each whole sentence against patterns and renders Russian. A wrong ending is worse than no translation: skip a sentence you cannot render correctly.

Project root: "D:\Claude work place\DF" (quote paths). Read first: `docs/STYLE.md`, `docs/GLOSSARY.md`, `docs/BATCH_BRIEF_PATTERNS.md` (the pattern syntax and the gender rule; follow it, but write to the files named here), and as examples `data/patterns.tsv`, `data/patterns_ann.tsv`. Russian spelling and agreement: https://therules.ru/.

## Input

`work/legends_in.txt`: 558 English sentences seen on legends pages (one per line, a few are fragments). Most share a few dozen shapes, e.g.
- `In 1, the kobold Stlunker became a criminal in The Hollow of Artifacts.`
- `In the late summer of 4, the troglodyte Rokub Fatetangles attacked the kobold Pisradis.`
- `... fought with the kobold Pisradis. While defeated, the latter escaped unscathed.`
- `In 2, a yak bone figurine was stolen from Carmineesteemed by the kobold Lrubukushrombis during The Theft at Carmineesteemed and brought to The Hollow of Artifacts.`
- `Riddlednight the Present Gaze was a cave.`
Also the page titles `Name, "Nickname", forgotten beast` / `..., male human maelstrom worshipper` (see `work/legends_capture.txt`).

## Rules

- Names stay English and unchanged: people (`Stlunker`, `Rokub Fatetangles`, `Alron Inkleaps the Power of Gravel`), sites, civilizations, events (`The Theft at Stolenwind`), worlds. Use `{N:any}` for them.
- Write the date prefix as its own patterns and the event as a `{N:tr}` slot, so every date form combines with every event: `In {1:num}, {2:tr}` -> `В {1} г. {2}`; `In the early summer of {1:num}, {2:tr}`, late/mid- seasons, `midwinter` etc. The inner event then starts with lowercase `the ...`: the engine retries a lowercase line in sentence case and lowercases the first letter of the result, so write event patterns starting with `The {1:np} {2:any} ...` (capital T). Check this works in tests; if it does not, write the lowercase form too.
- A creature named with its species (`the kobold Stlunker`): `The {1:np} {2:any}` -> `{1:nom,cap} {2}`; past-tense verbs agree with the species noun via `{1?m|f|n|pl}` (Russian agrees an apposition with its head noun: «кобольд Stlunker стал», «крыса X стала»). A bare name with no species (`Tharumi attacked ...`) has no known gender: use a noun phrase or present tense, or skip.
- Professions and objects after `a`/`an` (`became a criminal`, `a yak bone figurine`) are `{N:np}` when the lexicon has them (check with grep in `data/lex/*.tsv`, `data/lexicon.tsv`); otherwise `{N:tr}`. If a needed word is missing from the lexicon, list it in your reply instead of guessing a form.
- Slots must be separated by literal text; the English must match the sentence exactly, with the final period.
- Prefer one general pattern per event shape over one per sentence. Never put a specific name into a pattern.

## Output

1. Append patterns to `data/patterns_legends.tsv` (keep its comment line).
2. Append golden cases to the end of `tests/golden.tsv` under `# M4 legends`: one per pattern family, English TAB expected Russian, taken from the real input sentences.

Validation (mandatory, repeat until clean): `cd "D:/Claude work place/DF" && sh tools/cargo.sh test --release`. All tests must pass. Also run the probe on the whole input and report how many sentences translate:
`PROBE="D:/Claude work place/DF/work/legends_in.txt" sh tools/cargo.sh test --release probe -- --nocapture` (absolute path; if a sentence takes seconds, simplify the pattern: many `any` slots in a row are slow).

Edit only the two files above. Reply in English, at most six lines: patterns added; golden cases; sentences translated by the probe / total; missing lexicon words; blockers.
