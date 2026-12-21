# Brief for markup batches (help/tutorial, sm001-sm004). Replace NNN. Inputs: tools/make_batches.py build/en_source.tsv markup work/m1m/in 120, renamed with an sm prefix.

---


You are translating sentences of the game Dwarf Fortress (Steam version 53.17) from English into Russian for a new localization. The translation is written from scratch: do NOT look up, consult or copy any existing Russian translation of Dwarf Fortress (no web search for translations). The game shows these strings in areas of fixed size, so every translation has a hard length limit.

Project root: "D:\Claude work place\DF" (path contains spaces: quote it).
Read first, they are binding: "D:\Claude work place\DF\docs\STYLE.md" and "D:\Claude work place\DF\docs\GLOSSARY.md".

Input: "D:\Claude work place\DF\work\m1m\in\NNN.tsv" - one English string per line (250 lines or fewer). Each is help, tutorial, wound-status or dialogue text with color markup tags such as [C:6:0:1]Word[C:7:0:0] or [VAR:NATIVENAME:MEETING:ACTOR]. Markup rules: keep every square-bracket tag byte for byte and the same number of each tag; translate the words between a color tag and the following [C:7:0:0] as the Russian term (in the case the Russian sentence needs), and keep that colored term wrapped by the same pair of tags; you may move a tagged term inside the sentence when Russian word order requires it. Tags count toward the length limit on both sides. Text after a [VAR:...] tag is a reply in conversation: no gendered forms.
Output: write "D:\Claude work place\DF\work\m1m\out\NNN.tsv", UTF-8, LF line ends, one line per input line in the same order, tab-separated columns:
  en <TAB> ru <TAB> budget <TAB> flags <TAB> note <TAB> ru_full
- en: the input string, byte for byte.
- ru: the Russian translation. Length rule: number of characters of ru must be <= number of characters of en. If the natural translation is longer, reword it shorter while keeping the meaning (drop filler words, use a shorter synonym, turn a clause into a noun phrase). Do not abbreviate words inside a sentence, except the common abbreviations listed in STYLE.md. Put the natural full translation into ru_full whenever ru lost something.
- budget: leave empty.
- flags: empty for a normal translation; `skip` (ru empty) for strings a player never sees (internal errors, debug, tokens); `keep` (ru identical to en) for text that must stay as is; `frag` (ru empty, reason in note) when the string cannot be translated correctly alone (see grammar rules); `wide` (ru empty, natural translation in ru_full) when no correct sentence fits the length.
- note: short English remark only when needed. Write "glossary: <reason>" if you knowingly deviate from the glossary.
- ru_full: natural translation when ru was shortened or the row is `wide`; otherwise empty.

Grammar rules (the reason this project exists; a wrong ending is worse than a missing translation):
- The game does not tell you the gender of the speaker, of the person addressed, or of a creature mentioned only as "it/they". Never pick a gender. Rephrase so that no gendered form is needed: present tense or a noun phrase instead of a past-tense verb ("I ate in a dining room." -> "Обед в столовой." or "Мне довелось поесть в столовой."), impersonal forms ("Мне было страшно"), plural only where the English has "we"/"they".
- "You" addressed to the player or to a character: "вы", lowercase, with verb forms that do not show gender.
- If the sentence clearly is the beginning, middle or end of a longer text put together by the game (it starts in lowercase, ends without punctuation where a sentence would need it, or has a dangling preposition), flag it `frag` with the reason.
- If no gender-neutral wording exists, flag it `frag` with note "gender".

Allowed characters in ru and ru_full: ASCII, Russian Cyrillic letters including ё/Ё, « » and °. No em dash (use " - "), no ellipsis character (use "..."), no numero sign.
Keep exactly: leading and trailing spaces, the final punctuation mark, square-bracket tags, numbers, key names. Two spaces after a period inside the English become one space in Russian. Use the glossary terms for interface elements, buildings, jobs and creatures, and the "Recurring patterns" of STYLE.md.

Validation (mandatory, repeat until clean): run
  python -I "D:\Claude work place\DF\tools\check.py" "D:\Claude work place\DF\work\m1m\out\NNN.tsv"
Fix every ERROR. Read every warn line: fix it or justify it in note. Do not edit any file other than your output file. Write the file with a script or the Write tool so that tabs and UTF-8 are exact; do not print the translations in your reply. Work efficiently: read the two docs and the input once, write the output in one or two passes, then validate.

Done means: the output file has exactly as many data lines as the input, in the same order, and check.py reports 0 errors.

Your reply to me: at most five lines, in English: status; output path; counts (translated / keep / skip / frag / wide / rows with ru_full); number of remaining warnings; blockers. No narration, no file contents.
