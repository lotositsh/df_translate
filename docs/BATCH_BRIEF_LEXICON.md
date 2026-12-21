# Brief for lexicon batches (M2, Sonnet subagent, `model: sonnet`). Replace NNN (l001...).
Inputs: `python -I tools/make_lex_batches.py` (from `build/raw_names.tsv`, made by `tools/extract_raws.py`). Accept: move to `data/lex/`, then `.toolchain/venv/Scripts/python.exe -I tools/check_lex.py data/lexicon.tsv data/lex/*.tsv` (0 errors; duplicates across batches show here). build_dist concatenates them.

---

You are building the Russian lexicon for a new Dwarf Fortress (Steam 53.17) localization. Written from scratch: do NOT consult any existing Russian translation of Dwarf Fortress. The game composes text such as "iron battle axe", "giant cave spider", "granite blocks"; a runtime engine renders it in Russian from your lexicon, declining nouns and making adjectives agree. A wrong ending is worse than a missing word.

Project root: "D:\Claude work place\DF" (quote paths, they contain spaces).
Read first (binding): "D:\Claude work place\DF\docs\STYLE.md", "D:\Claude work place\DF\docs\GLOSSARY.md", and the example file "D:\Claude work place\DF\data\lexicon.tsv" (format reference; never edit it).

Input: "D:\Claude work place\DF\work\m2\in\NNN.tsv", tab-separated: kind, en_sg, en_pl, en_adj, source file. Kinds: item, material, color, shape, bodypart, creature, plant.
Output: "D:\Claude work place\DF\work\m2\out\NNN.tsv", UTF-8, LF, tab-separated lexicon lines, in input order. No comments, no header.

Line shapes:
- n <TAB> en_sg <TAB> en_pl <TAB> GA <TAB> 12 forms joined by "|"
  GA = grammatical gender m/f/n, or p for nouns that exist only in the plural (ножницы, штаны, кальсоны, сани; give the plural forms in all 12 slots), + animacy a (living creatures, people, animals incl. vermin) or i (everything else, also body parts and plants).
  Forms in this order: singular nom|gen|dat|acc|ins|prep, then plural nom|gen|dat|acc|ins|prep. Lowercase. A multi-word noun gives the whole phrase in each form with every word declined ("боевой топор|боевого топора|..."). Animate accusative = genitive (sg masculine, and all plurals). For a noun that has no plural in Russian, repeat suitable forms but still give 12. Prepositional form without the preposition.
- a <TAB> en <TAB> adjective lemma (masculine nominative singular, must end in -ый, -ий or -ой) [<TAB> p for possessive adjectives of the медвежий/волчий type]
- g <TAB> en <TAB> invariable Russian text placed after the noun (for example a genitive: "из гранита", "коровы").

What to write per kind (one or more lines per input row):
- item, shape, bodypart, plant: one n line (en_sg, en_pl from the input). Item names: use the GLOSSARY term if present.
- creature: one n line. Use the Russian name of the real animal where it exists; giant X = "гигантский X"; "X man"/"X woman" (animal people) = "человек-X"/"женщина-X" with both parts declined ("человека-волка"), plural "люди-X"/"женщины-X". Baby and child names (calf, puppy, X chick, X joey) as the Russian young-animal word or "детёныш X-gen". If en_adj is non-empty and not already written in this file as a modifier, add one g line: en_adj -> the genitive singular of the creature ("коровы", "гигантского паука"); it is used for products such as "cow leather" -> "кожа коровы".
- material: one n line for the substance (en_sg; en_pl = en_sg; forms of a mass noun), plus one modifier for "granite blocks", "iron bars": an a line when a common relative adjective exists (гранитный, железный, медный, кварцитовый), otherwise a g line "из X-gen".
- plant: one n line, and if en_adj is non-empty an a line (дубовый, ивовый) when a common adjective exists, else a g line with the genitive.
- color: one a line only (en -> adjective lemma: "алый", "лазурный"). If no adjective exists use a g line with an invariable word ("цвета хаки").

Rules: every English key appears at most once per kind of line (n keys unique, modifier keys a/g unique together); skip a row only if its English key duplicates a key already written (note nothing). Allowed characters: Cyrillic letters including ё, space, hyphen. Keys are copied byte for byte from the input.

Validation (mandatory, repeat until clean):
  "D:\Claude work place\DF\.toolchain\venv\Scripts\python.exe" -I "D:\Claude work place\DF\tools\check_lex.py" "D:\Claude work place\DF\work\m2\out\NNN.tsv"
Fix every ERROR. Each warn line means the morphology dictionary disagrees with your forms: check that word, fix it, or keep it if your form is the correct one for this meaning. Edit only your output file. Write it with a script or the Write tool; do not print the lexicon in your reply.

Done means: every input row is covered, check_lex.py reports 0 errors.
Reply: at most five lines, English: status; output path; counts (n / a / g lines); remaining warnings; blockers.
