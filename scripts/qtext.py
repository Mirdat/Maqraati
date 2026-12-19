"""Quran text helpers for word alignment.

words(s, a)  -> list of (glyph_kind, word_text) for one ayah, one entry per mushaf
               word glyph (the ayah-end glyph is not included). glyph_kind is
               "w" for a recited word, or None for a glyph that is not recited
               (the hizb mark ۞ at the start, the sajda mark ۩ at the end).
spoken(word) -> the word as plain Arabic letters, close to how it is pronounced.
"""
import json, os, re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = json.load(open(os.path.join(ROOT, "quran.json")))
M = json.load(open(os.path.join(ROOT, "mushaf.json")))
OFF = [0]
for _s in Q["t"]:
    OFF.append(OFF[-1] + len(_s))
GLYPHS = Counter()
for pg in M:
    for ln in pg["l"]:
        if ln.get("t"):
            for gid, c in ln["r"]:
                GLYPHS[gid] += c

LET = re.compile(r"[\u0621-\u064A]")
# words written as one token in this text but as two glyphs in the Madinah mushaf:
# (surah, ayah) -> (token letters, how many letters go into the first part)
SPLIT = {(15, 7): ("لوما", 2), (27, 20): ("مالي", 2), (36, 22): ("ومالي", 3),
         (37, 164): ("ومامنا", 3), (41, 47): ("مامنا", 2)}


def base(t):
    return "".join(LET.findall(t))


def split_after(tok, k):
    n = 0
    for i, ch in enumerate(tok):
        if LET.match(ch):
            n += 1
            if n == k + 1:
                return tok[:i], tok[i:]
    raise ValueError(tok)


def words(s, a):
    t = Q["t"][s - 1][a - 1].replace("\u2009", "")
    toks = [x for x in t.split() if LET.search(x) or x in ("۞", "۩")]
    out = []
    for x in toks:
        pre = x.startswith("۞")
        post = x.endswith("۩")
        x = x.replace("۞", "").replace("۩", "")
        if pre:
            out.append((None, "۞"))
        if x:
            key = SPLIT.get((s, a))
            if key and base(x) == key[0]:
                p1, p2 = split_after(x, key[1])
                out += [("w", p1), ("w", p2)]
            else:
                out.append(("w", x))
        if post:
            out.append((None, "۩"))
    need = GLYPHS[OFF[s - 1] + a] - 1
    if len(out) != need:
        raise ValueError(f"{s}:{a} has {len(out)} words but {need} glyphs")
    return out


MUQ = {"ا": "الف", "ل": "لام", "م": "ميم", "ص": "صاد", "ر": "را", "ك": "كاف", "ه": "ها",
       "ي": "يا", "ع": "عين", "ط": "طا", "س": "سين", "ح": "حا", "ق": "قاف", "ن": "نون"}
MUQ_SET = {"الم", "المص", "الر", "المر", "كهيعص", "طه", "طسم", "طس", "يس", "ص", "حم", "عسق", "ق", "ن"}


def is_muqattaat(s, a, i, w):
    return i == 0 and (a == 1 or (s, a) == (42, 2)) and base(w) in MUQ_SET and \
        ("\u0653" in w or base(w) == "طه")


def spoken(w, muq=False):
    if muq:
        return " ".join(MUQ[c] for c in base(w))
    w = w.replace("ـ", "")
    w = re.sub("[\u0621-\u064A][\u0652\u06E0]", "", w)      # letters marked silent (rounded zero)
    w = w.replace("ىٰ", "ى")
    w = re.sub("و\u0670", "ا", w)                            # صلوٰة → صلاة
    w = w.replace("\u0670", "ا").replace("ٱ", "ا")
    w = w.replace("\u06E5", "و").replace("\u06E6", "ي").replace("\u06E7", "ي")
    w = w.replace("\u0654", "ء").replace("\u0655", "ء")
    return base(w)


BASMALA = ["بسم", "الله", "الرحمن", "الرحيم"]

if __name__ == "__main__":
    n = 0
    for s in range(1, 115):
        for a in range(1, len(Q["t"][s - 1]) + 1):
            ws = words(s, a)
            n += len(ws)
            for i, (k, w) in enumerate(ws):
                if k and is_muqattaat(s, a, i, w):
                    print(s, a, w, "->", spoken(w, True))
    print("glyph words", n)
    print([spoken(w) for k, w in words(2, 177) if k])
    print([spoken(w) for k, w in words(1, 7) if k])
