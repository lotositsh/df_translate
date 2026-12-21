"""Generated-text corpora through the translator: sentences the Lua generators, the raws and the exe build at run time,
which tools/ui_sweep.sh (whole exe strings) cannot see. One probe run over all corpora.
Usage: python -I tools/corpus_sweep.py  -> per corpus: lines, MISS (no translation), LATIN (translated but English
words left inside); lists in build/corpus_<name>.txt. Project done = MISS 0 and LATIN 0 (exceptions in PLAN.md)."""
import os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CORPORA = ["artform_sents", "beast_sents", "item_sents", "legends_in", "combat_in", "golden_en", "bk_in", "g_in",
           "g_items_in", "appearance_strings", "book_strings", "mythical_probe", "sites_probe", "legends_capture4", "pref_sents",
           "item_names", "unit_headers", "job_cancels", "stray_animals", "book_forms", "name_glosses", "key_hints", "occasion_sents", "epithet_sents", "live1_capture", "live2_capture", "live3_capture", "live4_capture", "live5_capture", "item_states",
           "thoughts", "changes", "save_rows", "label_nums", "tiles", "legends_verbs", "wrap_split", "wrap_whole"]
# item_names, book_forms, item_states: tools/sample_items.py; unit_headers, job_cancels, stray_animals, key_hints: tools/sample_units.py;
# name_glosses: tools/sample_names.py; occasion_sents: tools/sample_occasions.py; epithet_sents: tools/sample_epithets.py;
# live1..live5_capture: dfrus/capture.txt of the 2026-11-21 game sessions (every line the hook
# drew in English)
# thoughts (H1): tools/sample_thoughts.py; changes (H4): sample_changes.py; save_rows, label_nums (H2, H5):
# sample_rows.py; tiles (H3): sample_tiles.py; legends_verbs (H7): sample_legevents.py (per exe event function); wrap_split, wrap_whole (H6, the
# joiner model; wrap_split waits for live evidence): sample_wrap.py, then tools/count_wrap.py
CAPTURES = {"live1_capture", "live2_capture", "live3_capture", "live4_capture", "live5_capture", "legends_in", "legends_capture4", "bk_in", "g_in", "g_items_in", "combat_in", "golden_en"}
lines, owner = [], []
for c in CORPORA:
    p = f"work/{c}.txt"
    if not os.path.exists(p):
        print(f"{c:20} (missing file)"); continue
    for l in open(p, "rb").read().split(b"\n"):
        l = l.rstrip()
        try:  # corpora saved as UTF-8 text: give the probe the CP437 bytes the game draws ("Ü" = 154)
            l = l.decode("utf-8").encode("cp437")
        except (UnicodeDecodeError, UnicodeEncodeError):
            pass
        # captures lost accented name letters as "?" ("Olng? Heldhex"): put a CP437 letter back (130 = é)
        # (captures only: a generated title may end in a real "?", "Can the Denial Save The World? occurred in")
        if c in CAPTURES:
            l = re.sub(rb"(?<=[A-Za-z])\?(?=[A-Za-z ,'])|(?<=[ \"(])\?(?=[a-z])|^\?(?=[a-z])", bytes([130]), l)
        if l and re.search(rb"[a-z]", l):
            lines.append(l); owner.append(c)
open("build/corpus_in.txt", "wb").write(b"\n".join(lines))  # no trailing newline: the probe would read an empty last line
env = dict(os.environ, PROBE=os.path.abspath("build/corpus_in.txt"), CARGO_TARGET_DIR=os.path.abspath("hook/target_lead"))
out = subprocess.run(["sh", "../tools/cargo.sh", "test", "--release", "probe", "--", "--nocapture"], cwd="hook", env=env,
                     capture_output=True).stdout.decode("utf-8", "replace")
res = [l for l in out.split("\n") if l.startswith(("OK ", "MISS"))]
assert len(res) == len(lines), (len(res), len(lines))
# Latin left in a translation: a word of 3+ ASCII letters outside markup tags [..] (names are Cyrillic by rule)
LATIN = re.compile(r"(?<![\[:/A-Za-z])[A-Za-z]{3,}(?![A-Za-z]*[\]:])")
# Latin that is right on screen: test placeholder names of the corpora (not game names), key names, rhyme-scheme
# letters (AABB is usual notation in Russian too), the interval notation 1-xxx-O, SDL/DF credits
OK_LATIN = re.compile(r"\b(Tarn Adams|Bay 12 Games|Urist Mc[A-Z][a-z]+|McAxe|Shift|Ctrl|wasd|Alt|Enter|Tab|Esc|SDL|DirectMedia|Simple|Layer|DF|"
                      r"[A-F]{3,8}|[0-9]-[xO0-9-]+[O]?)\b")
# corpora of pieces: the game never shows a piece alone, so a piece without a row is not a miss (only English left counts)
PIECES = {"appearance_strings", "book_strings"}
stat = {}
for en, r, c in zip(lines, res, owner):
    s = stat.setdefault(c, {"n": 0, "MISS": [], "LATIN": []})
    s["n"] += 1
    if r.startswith("MISS"):
        if c not in PIECES:
            s["MISS"].append(en.decode("cp437"))
    elif LATIN.search(OK_LATIN.sub("", re.sub(r"\[[^\]]*\]", "", r[5:]))):
        s["LATIN"].append(en.decode("cp437") + "\t" + r[5:])
tm = tl = 0
for c, s in stat.items():
    open(f"build/corpus_{c}.txt", "w", encoding="utf-8").write(
        "".join(f"MISS\t{x}\n" for x in s["MISS"]) + "".join(f"LATIN\t{x}\n" for x in s["LATIN"]))
    tm += len(s["MISS"]); tl += len(s["LATIN"])
    print(f"{c:20} {s['n']:6}  MISS {len(s['MISS']):5}  LATIN {len(s['LATIN']):5}  build/corpus_{c}.txt")
print(f"{'total':20} {len(lines):6}  MISS {tm:5}  LATIN {tl:5}")
# the hook gives up on a line after 250 ms (it stays English): lines near the limit flip between runs
slow = [l for l in out.split("\n") if l.startswith("SLOW") and int(l.split()[1]) >= 150]
open("build/corpus_slow.txt", "w", encoding="utf-8").write("\n".join(slow) + "\n")
print(f"slow (>=150 ms of 250): {len(slow)}  build/corpus_slow.txt")
