"""H6 corpus: exe running text that the game wraps before drawing, cut where the hook's joiner stops joining rows.
The hook (lib.rs goes_into/add) joins a next-row piece only when the row had 2+ pieces or the piece starts lowercase or
with a digit; a paragraph starts only with a piece that ends open (not . ! ? :). A wrapped row that starts with a
capital ("Serve a deity...", "Armok", "Dwarf Fortress"), a quote or a bracket therefore starts a new unit, and each unit
is translated alone. Model: one piece per row (tooltips and menu paragraphs are drawn row by row), greedy wrap that
keeps double spaces, widths seen in the live captures (24: toolbar tooltips "Recenter on the deepest ", 46: main menu
"Your citizens will build, mine, craft, trade, "). Writes work/wrap_split.txt: only units that differ
from the whole string; wrap_whole.txt: the whole strings; wrap_map.tsv: unit -> whole (count a unit only when its whole
translates: a whole miss is ui_sweep's class). Count: python -I tools/count_wrap.py after tools/corpus_sweep.py."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
WIDTHS = (24, 46)
EXE = r"D:\steam\steamapps\common\Dwarf Fortress 975370\Dwarf Fortress.exe"
# the ui_sweep filter for on-screen text, without its length cap (long text is the point here)
KEEP = re.compile(r"^[A-Z][A-Za-z' ,/()-]*[a-z][A-Za-z' ,/()!?.:;\"-]*$")
DROP = re.compile(r"_|[A-Z]{3,}[a-z]|[a-z][A-Z]|\.(cpp|txt|png|dll)|^[A-Z][a-z]+[A-Z]")


def wrap(text, width):
    """greedy wrap on single spaces; a row keeps its trailing space like the game draws it"""
    rows, cur = [], ""
    for tok in re.split(r"(?<= )(?=[^ ])", text):  # tokens keep their trailing spaces ("settlements.  ")
        if cur and len(cur.rstrip()) + len(tok.rstrip()) > width:
            rows.append(cur); cur = tok
        else:
            cur += tok
    return rows + [cur] if cur else rows


def units(rows):
    """the hook's joining rule for one piece per row"""
    out, cur = [], None
    for r in rows:
        if cur is not None and (r[:1].islower() or r[:1].isdigit()):
            cur += r if cur.endswith(" ") else " " + r
            continue
        if cur is not None:
            out.append(cur)
        cur = r
        if not r.rstrip() or r.rstrip()[-1] in ".!?:":  # a closed row is translated alone, starts nothing
            out.append(cur); cur = None
    return out + ([cur] if cur is not None else [])


def main():
    # whole exe strings: work/exe_runs.txt cuts at 80 characters, the paragraphs are longer
    src = [m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{4,}", open(EXE, "rb").read())]
    seen, out, whole, pairs = set(), [], [], []
    for s in src:
        # running text only: a sentence of 4+ words (labels are not wrapped)
        if len(s) <= min(WIDTHS) or len(s.split()) < 4 or s.rstrip()[-1] not in ".!?" or not KEEP.match(s) or DROP.search(s):
            continue
        whole.append(s.strip())
        for w in WIDTHS:
            for u in units(wrap(s, w)):
                u = u.strip()
                if u and u != s.strip() and u not in seen and re.search("[a-z]", u):
                    seen.add(u); out.append(u); pairs.append(f"{u}\t{s.strip()}")
    for path, rows in (("wrap_split.txt", out), ("wrap_whole.txt", whole), ("wrap_map.tsv", pairs)):
        open("work/" + path, "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print(len(whole), "sentences,", len(out), "units")


assert wrap("aa bb.  Cc dd", 6) == ["aa bb.  ", "Cc dd"]
assert units(["Set hauling routes for ", "minecarts."]) == ["Set hauling routes for minecarts."]
assert units(["Pray to ", "Armok, God of Blood."]) == ["Pray to ", "Armok, God of Blood."]
if __name__ == "__main__":
    main()
