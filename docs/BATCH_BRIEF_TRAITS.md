# Brief for trait-predicate batches (M3 unit descriptions, Sonnet subagent, `model: sonnet`). Replace NNN.
Inputs: work/m3t/in/tNNN.tsv (fragments from build/en_source.tsv). Accept: move to data/traits/, then `python -I tools/gen_traits.py`.

---

You are translating personality and body traits for a new Dwarf Fortress (Steam 53.17) Russian localization (from scratch: do not consult existing Russian translations). The game describes a creature in sentences "He <trait>." / "She <trait>." (e.g. "She is quite ambitious.", "He finds moderation and self-control to be very important."). Because the pronoun tells the gender, we write a masculine and a feminine Russian sentence for every trait. A wrong ending is worse than a missing translation.

Project root: "D:\Claude work place\DF" (quote paths). Read first: "D:\Claude work place\DF\docs\STYLE.md" and "D:\Claude work place\DF\docs\GLOSSARY.md".

Input: "D:\Claude work place\DF\work\m3t\in\NNN.tsv" - one English trait per line, without subject and final period ("is quite ambitious").
Output: "D:\Claude work place\DF\work\m3t\out\NNN.tsv", UTF-8, LF, tab-separated, one line per input line, same order:
  en <TAB> ru_m <TAB> ru_f <TAB> note
- en: the input line byte for byte.
- ru_m: the full Russian sentence for "He <en>." with subject and final period: "Он весьма честолюбив."
- ru_f: the same for "She <en>.": "Она весьма честолюбива."
- Use present tense. Short adjectives, participles and past-tense verbs must agree with the gender (честолюбив / честолюбива). Keep the meaning exact; natural, concise Russian; no em dash, no ellipsis character.
- If the trait cannot be a complete sentence (it is cut off, debug text, or not a trait), leave ru_m and ru_f empty and write the reason in note.
- Body traits ("is short and skinny", "is long with a frail body") describe the creature's body: "Он низкий и тощий." / "Она низкая и тощая."; "is light" (weight) = "Он лёгкий." / "Она лёгкая."

Validation: every line has 4 tab-separated columns (note may be empty); ru_m starts with "Он ", ru_f with "Она "; both end with "." (or "!" / "?" if the English meaning needs it); allowed characters: Cyrillic incl. ё, ASCII punctuation, spaces. Check with a short script before finishing. Edit only your output file.
Reply in English, at most five lines: status; output path; counts (translated / empty); blockers.
