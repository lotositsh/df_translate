"""H1 corpus: unit thoughts and memories as the exe builds them (func 0x1a7220, pieces in work/fs_1a7220.txt):
"[C:7:0:0]" + He/She + verb ("felt ", "was ", "didn't feel ", "is in ") + "[C:n:0:1]" + emotion + memory verb
(" [C:5:0:0]" + "remembering |reliving |dwelling upon ") + " [C:7:0:0]" + circumstance + ".".
Live evidence (work/live1_capture.txt): "[C:7:0:0]She was [C:1:0:1]interested [C:5:0:0]remembering  [C:7:0:0]a fine
Trade Depot." -- the memory form drops the caption's preposition ("near a fine Trade Depot" -> "a fine Trade Depot") and
keeps the double space. Circumstances: the captions in data/thoughts (read-only) with slots filled; emotions: the exe list.
Writes work/thoughts.txt."""
import os, re, itertools
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

lines = [l.rstrip("\n") for l in open("work/fs_1a7220.txt", encoding="utf-8")]
EMO = lines[lines.index("annoyed"):lines.index("anything") + 1]
NOUNS = set("fondness|grim satisfaction|triumph|gaiety|joy|love|admiration|adoration|affection|agony|anguish|aversion|awe|"
             "despair|dislike|displeasure|empathy|enjoyment|ferocity|gratitude|hope|loathing|pleasure|self-pity|sympathy|"
             "tenderness|wonder|doubt".split("|"))


def verbs(e):
    """past and present verb the word class takes (the exe picks per emotion; the table itself is not read here)"""
    if e in ("grieved", "grieves", "raged", "rages"):  # verbs of their own; "panicked" is an adjective (no "panics")
        return ["", ""]
    if e == "anything":
        return ["didn't feel ", "doesn't feel "]
    if e == "existential crisis":
        return ["was in ", "is in "]
    return ["felt ", "feels "] if e in NOUNS else ["was ", "is "]



MEMORY = ["remembering ", "reliving ", "dwelling upon "]
FILL = {"[quality]": ["fine", "very fine", "splendid", "wonderful", "completely sublime"],
        "[a quality]": ["a fine", "a legendary"], "[building]": ["Trade Depot", "Bed", "Statue", "Table"],
        "[somebody]": ["Urist McAxe"], "[his]": ["[his]"], "[he]": ["[he]"],  # filled per line: they agree with the subject "[skill]": ["Mining"],
        "[research]": ["the nature of time"], "[entity]": ["The Council of Streams"], "[vermin]": ["a giant rat"],
        "[book]": ["The Dark Pits"], "[topic]": ["the stars"], "[site]": ["Reasontreason"], "[a baby]": ["a baby"],
        "[value]": ["family"], "[syndrome]": ["a fever"], "[relative]": ["mother"], "[relation]": ["friend"],
        "[meal]": ["a legendary meal", "a truly decadent dish", "a fine dish", "a pretty decent meal"],
        "[drink]": ["a drink", "a pretty decent drink", "a wonderful drink", "a legendary drink"],
        "[dining room]": ["a legendary dining room", "an awful dining room", "a horribly substandard dining room"],
        "[bedroom]": ["a bedroom like a personal palace", "a very good bedroom", "a poor bedroom"],
        "[setting]": ["a setting worthy of legends", "a fantastic setting", "an awful setting"],
        "[tomb quality]": ["a legendary", "a good", "an awful"],
        "[item]": ["a truly splendid item", "an exceptional item", "a well-crafted item"], "[poetic form]": ["The Rhyme"],
        "[musical form]": ["The Song"], "[dance form]": ["The Step"], "[level]": ["high"], "[interaction]": ["a curse"],
        "[deity]": ["Armok"], "[animal]": ["dog"], "[a toy]": ["a toy"], "[meet]": ["meeting"], "[varying]": ["varying"]}
PREP = re.compile(r"^(as (he|she) was caught up in |(near|while|after|at|upon|when|during|due to|by|as|in|on) )")


def circumstances():
    out = []
    for f in ("circumstances", "circumstances_extra", "memories"):
        for l in open(f"data/thoughts/{f}.tsv", encoding="utf-8"):
            en = l.split("\t")[0].strip()
            if not en or en.startswith("#"):
                continue
            slots = re.findall(r"\[[a-z ]+\]", en)
            if {"[varying]", "[level]", "[a baby]", "[vermin]", "[syndrome]", "[interaction]", "[dance form]", "[poetic form]",
                "[musical form]"} & set(slots):  # DFHack placeholders: the exe shape or the generated value is unknown
                continue
            for vals in itertools.islice(itertools.product(*[FILL.get(s, [s.strip("[]")]) for s in slots]), 3):
                c = en
                for s, v in zip(slots, vals):
                    c = c.replace(s, v, 1)
                out.append(c)
    return list(dict.fromkeys(out))


def main():
    circs, out = circumstances(), []
    for i, c in enumerate(circs):  # every circumstance: current and memory form, both pronouns
        e, col, pro = EMO[i % len(EMO)], 1 + i % 6, ("She", "He")[i % 2]
        c = c.replace("[he]", pro.lower()).replace("[his]", "her" if pro == "She" else "his")
        out.append(f"[C:7:0:0]{pro} {verbs(e)[i % 2]}[C:{col}:0:1]{e} [C:7:0:0]{c}.")
        m = PREP.sub("", c)
        out.append(f"[C:7:0:0]{pro} {verbs(e)[0]}[C:{col}:0:1]{e} [C:5:0:0]{MEMORY[i % 3]} [C:7:0:0]{m}.")
    for i, e in enumerate(EMO):  # every emotion with every verb, one circumstance
        for v in verbs(e):
            c = circs[i % len(circs)].replace("[he]", "he").replace("[his]", "his")
            out.append(f"[C:7:0:0]He {v}[C:{1 + i % 6}:0:1]{e} [C:7:0:0]{c}.")
    open("work/thoughts.txt", "w", encoding="utf-8").write("\n".join(dict.fromkeys(out)) + "\n")
    print(len(circs), "circumstances,", len(EMO), "emotions,", len(out), "lines")


assert PREP.sub("", "near a fine Trade Depot") == "a fine Trade Depot"
if __name__ == "__main__":
    main()
