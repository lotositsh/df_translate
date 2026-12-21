# Brief: art form descriptions (poetic, musical, dance forms), Sonnet subagent

Dwarf Fortress (Steam 53.17) Russian localization. The game generates descriptions of poetic, musical and dance forms from fixed English pieces and shows them in legends and fortress mode. The engine splits a description into sentences and matches each sentence against patterns. A wrong ending is worse than no translation.

Project root: "D:\Claude work place\DF" (quote paths). Read first: `docs/STYLE.md`, `docs/GLOSSARY.md`, `docs/BATCH_BRIEF_PATTERNS.md` (pattern syntax: `{N:any}`, `{N:tr}`, `{N:np}`, `{N:num}`, cases, `{N?m|f|n|pl}`), examples in `data/patterns.tsv` and `work/gen_legends.py` (a generator that writes `data/patterns_legends.tsv`). Russian rules: https://therules.ru/.

## Input
- `work/artform_sents.txt`: 1258 unique real sentences from 97 generated forms of a test world (from the legends XML export `work/region2-00100-01-01-legends.xml`, tags poetic_form/musical_form/dance_form, `[B]` removed). Examples:
  - `The Azure Fragrance is a dramatic poetic form, originating in The Fondled Works.`
  - `The poem is divided into a couplet and five tercets.`
  - `Each line has eight feet with an accent pattern of stressed-stressed (qualitative spondaic octameter).`
  - `This vigorous straight-lined section is punctuated by straight walks, spins and repeated kicks.`
- `work/artform_missing.txt`: 162 English pieces from the exe that build these sentences (the full vocabulary of the generator; use them to make patterns general, beyond the 1258 samples).

## Rules
- Names of forms, works, civilizations and places stay English: `{N:any}`.
- Write a generator `work/gen_artforms.py` (like `work/gen_legends.py`) that writes `data/patterns_artforms.tsv` (first line a `#` comment). Use tables for the closed word sets (feet counts, line counts, stanza names, meters, dance moves, instruments, adjectives like vigorous/dramatic): a pattern with `{N:@table}` or one line per value, whichever the engine supports (see `hook/src/text.rs`, `Kind::Table`, and how `@mood` is used in `data/dict.tsv`/`data/patterns.tsv`).
- Terms: use standard Russian terms of poetics and music: двустишие, терцет, катрен, стопа, спондей, ямб, хорей, октаметр (восьмистопный), контрапункт, мелодия, гармония, ритм, темп, лад, такт.
- Numbers as words in English ("eight feet") -> agree in Russian (восемь стоп, две стопы, одна стопа).
- Do not translate a sentence you cannot render correctly; list skipped shapes in your reply.

## Output and validation
1. `work/gen_artforms.py` and its output `data/patterns_artforms.tsv`.
2. Golden cases at the end of `tests/golden.tsv` under `# art forms`: one per pattern family, from the real sentences.
3. Register the new file: add `data/patterns_artforms.tsv` after `data/patterns_legends.tsv` in `tools/build_dist.sh` (line with `cat data/patterns.tsv ...`) and add `+ &read("patterns_artforms.tsv")` after `&read("patterns_legends.tsv")` in `hook/src/text.rs` (the loader line). These are the only edits allowed outside your files.
4. `cd "D:/Claude work place/DF" && sh tools/cargo.sh test --release` must pass. Probe: `cd "D:/Claude work place/DF/hook" && PROBE="D:/Claude work place/DF/work/artform_sents.txt" sh ../tools/cargo.sh test --release probe -- --nocapture` prints `MISS` lines; count them before and after (start: 1246 of 1258 miss). If a sentence takes seconds, simplify patterns.

Reply in English, at most six lines: patterns; golden cases; probe misses before/after; skipped shapes; blockers.
