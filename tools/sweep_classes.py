"""Splits the ui_sweep misses into classes, so the count that matters is not drowned in noise.
Usage: python -I tools/sweep_classes.py  (after sh tools/ui_sweep.sh) -> counts, build/sweep_class_<name>.txt
Classes:
  noise     binary garbage cut out of the exe (words unknown to every English text we have)
  debug     developer messages (errorlog, crash and load errors): never on the game screen
  fragment  piece of a sentence the game builds (ends on a function word, starts lowercase, trailing comma...):
            measured by the generated corpora (tools/sweep_all.py), not here
  sentence  whole sentence (ends with . ! ?) with no translation
  label     everything else: a whole label with no translation (the class to fix first)"""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
vocab = set()
for p in ["data/dict.tsv", *glob.glob("data/m1/*.tsv"), *glob.glob("data/lex/*.tsv"), "build/raw_names.tsv"]:
    for l in open(p, encoding="utf-8", errors="replace"):
        vocab.update(w.lower() for w in re.findall(r"[A-Za-z']+", l.split("\t")[0] if "raw_names" not in p else l))
# words seen in 3+ distinct exe strings are real words; cut-out garbage ("Afj", "LQs") is not
seen = {}
for l in set(open("work/exe_runs.txt", encoding="utf-8", errors="replace")):
    for w in set(x.lower() for x in re.findall(r"[A-Za-z']+", l)):
        seen[w] = seen.get(w, 0) + 1
vocab.update(w for w, n in seen.items() if n >= 3 and len(w) > 1)
DEBUG = re.compile(r"error|crash|load game|unrecognized|invalid|token|lua|fmod|warning|failed|fails|null|overflow|could not"
                   r"|file|missing|mismatch|nemid|patched|definition|syndrome|tissue|sysreq|thread|nuked|bad |unknown .* material"
                   r"|cannot generate|sound|dsp|plugin|codec|soundcard|url|playback|syncpoint|parallelism|unit length|\.bank|nineslice|toady|not added|reference|graphics|id number|count fails|corrupt|assert|init|buffer|texture|sdl|\bid\b", re.I)
FUNC = r"(a|an|the|of|to|in|on|by|for|with|from|and|or|as|at|is|was|that|you|your|my|me|we|be|are|has|have|had|into|than|his|her|its|their|this|these|been|were|but|not|no|so|if|who|which|while|when|like|about|over|under|upon|through|it|they|he|she|i|our|any|some|such|very|can|will|would|could|should|must|may)"
FRAG = re.compile(rf"(?i:( {FUNC}|[,:;\-]|^{FUNC})$)|^[a-z]|^ |  |\($")
# the probe trims trailing spaces: "Ignite " (a piece the game continues) must not count as the label "Ignite"
exe = set(l.rstrip("\n") for l in open("work/exe_runs.txt", encoding="utf-8", errors="replace"))
KEYS = {"Backspace", "Insert", "Lgui", "Rgui", "Lshift", "Rshift", "Lctrl", "Rctrl", "Lalt", "Ralt", "Scrollock", "Sysreq", "Mwheel"}
def words(s): return re.findall(r"[A-Za-z']+", s)
def cls(s):
    if s in KEYS: return "debug"  # key names stay as printed on the keyboard
    if s + " " in exe and s not in exe: return "debug" if DEBUG.search(s) else "fragment"
    w = words(s)
    known = sum(x.lower() in vocab for x in w)
    long_known = sum(len(x) >= 3 and x.lower() in vocab for x in w)
    if not w or known * 2 < len(w) or not long_known or (len(w) == 1 and len(s) <= 3):
        return "noise"
    if DEBUG.search(s): return "debug"
    if FRAG.search(s): return "fragment"
    if re.search(r"[.!?]$", s): return "sentence"
    return "label"
out = {}
for l in open("build/ui_sweep.txt", encoding="utf-8", errors="replace"):
    if l.startswith("MISS "):
        s = l[5:].rstrip("\n")
        out.setdefault(cls(s), []).append(s)
for k in ["label", "sentence", "fragment", "debug", "noise"]:
    v = out.get(k, [])
    open(f"build/sweep_class_{k}.txt", "w", encoding="utf-8").write("\n".join(v) + "\n")
    print(f"{k:9} {len(v):5}  build/sweep_class_{k}.txt")
