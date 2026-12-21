# Brief template for label translation batches (Sonnet subagent, `model: sonnet`)

Replace `NNN` with the batch number. Launch several in parallel; each costs about 4% of a 5-hour window.

---

You are translating interface strings of the game Dwarf Fortress (Steam version 53.17) from English into Russian for a new localization. The translation is written from scratch: do NOT look up, consult or copy any existing Russian translation of Dwarf Fortress (no web search for translations). The strings are shown in fixed-width fields, so every translation has a hard width limit.

Project root: "D:\Claude work place\DF" (path contains spaces: quote it).
Read first, they are binding: "D:\Claude work place\DF\docs\STYLE.md" and "D:\Claude work place\DF\docs\GLOSSARY.md".

Input: "D:\Claude work place\DF\work\m1\in\NNN.tsv" - one English string per line (350 lines). Each is displayed by the game exactly as written, as a standalone label, button, header, list entry or status.
Output: write "D:\Claude work place\DF\work\m1\out\NNN.tsv", UTF-8, LF line ends, one line per input line in the same order, tab-separated columns:
  en <TAB> ru <TAB> budget <TAB> flags <TAB> note <TAB> ru_full
- en: the input string, byte for byte.
- ru: the Russian translation. Width rule: number of characters of ru must be <= number of characters of en. One character = one screen cell. If the natural translation is too long, first look for a shorter wording that keeps the exact meaning (this usually exists: prefer it over abbreviating), then a readable abbreviation as STYLE.md describes, and put the natural full translation into ru_full.
- budget: leave empty.
- flags: empty for a normal translation; `skip` (ru empty) for strings a player never sees (internal errors, debug, tokens); `keep` (ru identical to en) for text that must stay as is; `frag` (ru empty, reason in note) for strings that only work as part of a longer sentence; `wide` (ru empty, natural translation in ru_full) when no readable translation fits the width. Prefer `wide` over an ugly abbreviation: an abbreviation needs at least four letters before the period unless it is one of the common ones listed in STYLE.md, and a different word that changes the meaning is not acceptable either.
- note: short English remark only when needed (reason for frag, glossary deviation, ambiguity). Write "glossary: <reason>" if you knowingly deviate from the glossary.
- ru_full: natural unabbreviated translation, when ru was shortened or compromised, or the row is `wide`; otherwise empty.
Allowed characters in ru and ru_full: ASCII, Russian Cyrillic letters including ё/Ё, « » and °. No em dash, no ellipsis character, no numero sign.
Keep exactly: leading/trailing spaces, a final colon, square-bracket tags, numbers, key names. English Title Case becomes Russian sentence case. Use the context you know about Dwarf Fortress (fortress management, dwarves, labors, military, world generation, adventure mode, legends) to choose the right meaning of ambiguous words.

Validation (mandatory, repeat until clean): run
  python -I "D:\Claude work place\DF\tools\check.py" "D:\Claude work place\DF\work\m1\out\NNN.tsv"
Fix every ERROR. Read every warn line: fix it or justify it in note. Do not edit any file other than your output file. Write the file with a script or the Write tool so that tabs and UTF-8 are exact; do not print the translations in your reply. Work efficiently: read the two docs and the input once, write the output in one or two passes, then validate.

Done means: the output file has exactly as many data lines as the input, in the same order, and check.py reports 0 errors.

Your reply to me: at most five lines, in English: status; output path; counts (translated / keep / skip / frag / wide / rows with ru_full); number of remaining warnings; blockers. No narration, no file contents.
