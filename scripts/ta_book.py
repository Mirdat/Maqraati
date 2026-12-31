"""The books that are read aloud, as blocks of words (the app builds the same blocks and counts the same words: atAt() and atWn() in index.html), and the letters each word is heard as.
   A block: {"s": surah, "a": first ayah, "z": last ayah, "q": [ayahs recited whole] or None, "p": [[paragraph, kind], ...]}; its words are those of the recited ayahs, then those of the paragraphs."""
import json, os, re
TX = os.environ.get("TX", "tx")
QPC = json.load(open(os.path.join(os.path.dirname(__file__), "../data/qpc_words.json")))
SPLIT = re.compile(r"[\s{}﴿﴾]+"); RXA = re.compile(r"[\u0621-\u063f\u0641-\u064a\u0671-\u06d3\ufdf2\ufdfa-\ufdfd]")
SRC = {"jalalayn": "https://cdn.jsdelivr.net/gh/spa5k/tafsir_api@311a038bf532fa84566ca1bb2cdbeb210da3d5ed/tafsir/ar-tafsir-al-jalalayn/%d.json",
       "gharib": "https://cdn.jsdelivr.net/gh/spa5k/tafsir_api@311a038bf532fa84566ca1bb2cdbeb210da3d5ed/tafsir/al-muyassar-fi-al-gharib/%d.json",
       "siraj": "https://quranenc.com/api/v1/translation/sura/arabic_seraj/%d", "moyassar": "https://quranenc.com/api/v1/translation/sura/arabic_moyassar/%d", "saadi": "https://quranenc.com/api/v1/tafsir/sura/arabic_saadi/%d", "toon": "https://cdn.jsdelivr.net/gh/HsnSaboor/quran-api-toon@1587797c6f7ff686ba15a760ff7a4b2a2b051de2/tafsirs/arabic-tafsir-as-saadi/pages/%d.toon"}
# the long tafsirs: an entry for each ayah, the same text again for every ayah of a passage
LONG = {"fath": "fath-al-qadir-al-shawkani", "juzayy": "tafsir-ibn-juzay", "ashur": "ar-tafseer-tahrir-al-tanwir"}
SRC.update({k: "https://cdn.jsdelivr.net/gh/spa5k/tafsir_api@3dc9adbd08e899343a55ae1883fb32dc6fa2e480/tafsir/" + v + "/%d.json" for k, v in LONG.items()})
# Fath al-Qadir: under the first ayahs of these surahs the library has the text of the surah before once more: -1, their own text stands at the beginning of the next passage; 0, it is missing (a block without words, the app asks another library for its text). Or two surahs are in one text: "surah:first ayah": [its first paragraph, one after its last]
FX = {"87:1": [0, 117], "88:1": [117, None], "46:1": 0, **{f"{s}:1": -1 for s in (26, 28, 29, 30, 31, 32, 40, 41, 45, 59, 69, 85, 89, 93)}}
# what the authors say before the first ayah of a surah, and their introductions to the whole book. In the library it is at the end of the last ayah of the surah before (l: for each surah the first byte and the one after the last in that surah's file, and how many characters it is long),
# or it is left out; then it is taken from an open collection of texts, OpenITI, a file for each book (u; r: for each surah, 0 is the whole book, the first byte and the one after the last, or 0)
INTRO = json.load(open(os.path.join(os.path.dirname(__file__), "../data/at/intro.json")))
# on the end of Al-Baqarah and on Al 'Imran the author wrote twice, and the reader has the other wording, which stands in SRC["toon"], page by page: {surah: [from which ayah on, [[first ayah, last ayah, under which of them the text stands], ...], the heading]}
TWICE = {2: [237, [[277, 278, 278]]], 3: [1, [[62, 63, 62], [110, 111, 110]], "تفسير سورة آل عمران"]}

def raw(id, s):
    f = f"{TX}/{id}/{s}.json"
    if not os.path.exists(f):
        import time, urllib.request
        os.makedirs(f"{TX}/{id}", exist_ok=True)
        for k in range(6):
            u = SRC[id] % s; u = re.sub(r"^https://cdn\.jsdelivr\.net/gh/([^/]+/[^@/]+)@", r"https://raw.githubusercontent.com/\1/", u) if k % 2 else u      # jsDelivr refuses a file of a large repository now and then
            try: b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read(); json.loads(b); break
            except Exception as e:
                if k == 5: raise
                time.sleep(3 * (k + 1))
        open(f, "wb").write(b)
    j = json.load(open(f, encoding="utf8")); return j if isinstance(j, list) else j.get("ayahs") or j.get("result")

def toon(p):
    """a page of the other wording: {(surah, ayah): text}"""
    f = f"{TX}/toon/{p}.toon"
    if not os.path.exists(f):
        import time, urllib.request
        os.makedirs(f"{TX}/toon", exist_ok=True)
        for k in range(6):
            try: b = urllib.request.urlopen(SRC["toon"] % p, timeout=60).read(); break
            except Exception as e:
                if k == 5: raise
                time.sleep(3 * (k + 1))
        open(f, "wb").write(b)
    o = {}
    for l in open(f, encoding="utf8"):
        m = re.match(r"\s+(\d+),(\d+),(.*?)\s*$", l)
        if m: o[int(m[1]), int(m[2])] = json.loads(m[3]) if m[3].startswith('"') else m[3]
    return o
def twice(s):
    """the blocks of the other wording"""
    first, J = TWICE[s][:2]; P = json.load(open(os.path.join(os.path.dirname(__file__), "../quran.json")))["p"][s - 1]; n = len(P); X = {}
    for p in sorted(set(P[first - 1:])): X.update({a: x for (c, a), x in toon(p).items() if c == s})
    for a in range(first, n + 1):
        j = next((j for j in J if j[0] <= a <= j[1]), [a, a, a])
        if a == j[0]: yield a, j[1], [y.strip() for y in re.sub(r"[\u200e\u200f\u202a-\u202e\\]", "", X[j[2]]).split("\n") if split(y)]

def split(t): return [w for w in SPLIT.split(t) if RXA.search(w)]

def skel(w): return re.sub(r"[^\u0621-\u064a]|[\u0621-\u0627\u0640\u0648-\u064a]", "", w.replace("ة", "ه"))       # the letters that both spellings share
def fits(t, A):
    """how much of a piece stands in the ayah, word after word"""
    W = [x for x in map(skel, t.split()) if x]; best = 0
    for i in range(len(A)):
        j, c = i, 0
        for w in W:
            if j < len(A) and A[j] == w: c += 1; j += 1
            elif j + 1 < len(A) and A[j + 1] == w: c += 1; j += 2
        best = max(best, c)
    return best / len(W) if W else 0
def marks(b):
    """in a few ayahs the digital Al-Jalalayn has its marks the wrong way round: the ayah in plain quotes, and what explains it in the ayah's brackets"""
    if not b["a"] or not any('"' in t for t, _ in b["p"]): return
    A = [skel(w) for w in QPC[b["s"] - 1][b["a"] - 1] if not w.startswith("#")]; n = 0
    def quoted(m):
        nonlocal n
        if fits(m[2], A) < .6: return m[0]
        n += 1; return f"{m[1]}﴿{m[2].strip()}﴾"
    for x in b["p"]: x[0] = re.sub(r'(^|\s)"([^"﴿﴾]*)"(?=[\s.,،؛:]|$)', quoted, x[0])
    def bracket(m):
        k, f = len(split(m[1])), fits(m[1], A)
        return "" if not k else m[1] if k > 1 and f < .34 or f == 0 and len(m[1].strip()) > 3 else m[0]
    if n > 1:
        for x in b["p"]: x[0] = re.sub(r"﴿([^﴿﴾]*)﴾", bracket, x[0])

REF = re.compile(r"[^\S\n]*\[[^\[\]\n]*[0-9\u0660-\u0669][^\[\]\n]*\][^\S\n]*")
def clean(t):
    """a text of the long tafsirs, as its paragraphs [[text, kind], ...]; kind "v": a verse of poetry. Out of it: the numbers of the printed pages, and the names of the surahs that the quotations are from (a sign stands in their place; they are not read).
       The same rule as atClean() in index.html"""
    t = re.sub("[\u200b-\u200f\u202a-\u202e\u2060\ufeff]|&gt[;؛]", "", t); t = re.sub(r"\(p-[0-9\u0660-\u0669]+\)", " ", t)
    t = re.sub(r"(\S?)\s*(?:\A|\n)\s*(?:صفحة\s*[0-9\u0660-\u0669]+\s*(?=\n|\Z)\s*)+", lambda m: "" if not m[1] else m[1] + ("\n" if re.match(r"[.؟!:﴾»”\"')\]∗*]", m[1]) else " "), t)
    t = re.sub("\ue000 (?=[،؛.:)\\]»”“؟!])", "\ue000", REF.sub(" \ue000 ", t)); P = []
    for x in t.split("\n"):
        v = "v" if ("∗∗∗" in x or "\u060e" in x) and len(x) < 240 else ""; x = x.replace("\u060e", "").strip()
        if split(x): P += [[y, v] for y in soft(x)]
    return P
def soft(t):
    """a paragraph that goes on for more than a screen is broken after a full stop: atSoft() in index.html"""
    if len(t) <= 1100: return [t]
    o = []; q = 0; f = 0
    for m in re.finditer(r"[{﴿]|[}﴾]|[.؟!]\s+(?=\S)", t):
        if m[0] in "{﴿": q = 1
        elif m[0] in "}﴾": q = 0
        elif not q and m.start() - f > 420 and len(t) - m.start() > 260: o.append(t[f:m.start() + 1]); f = m.end()
    return o + [t[f:]]
def surahs(id): return range(0 if id in INTRO and INTRO[id]["r"][0] else 1, 115)      # 0: the author's introduction to the whole book
def piece(id, s):
    """the introduction as it stands in the open text, or "" """
    r = INTRO[id]["r"][s] if id in INTRO and s < 115 else 0; f = f"{TX}/{id}/open"
    if not r: return ""
    if not os.path.exists(f):
        import time, urllib.request
        os.makedirs(f"{TX}/{id}", exist_ok=True)
        for k in range(6):
            try: b = urllib.request.urlopen(urllib.request.Request(INTRO[id]["u"], headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read(); break
            except Exception as e:
                if k == 5: raise
                time.sleep(3 * (k + 1))
        open(f + ".new", "wb").write(b); os.replace(f + ".new", f)
    with open(f, "rb") as h: h.seek(r[0]); b = h.read(r[1] - r[0])
    # the glossary of Ibn Juzayy: the open text has its letters in the eastern order, he himself, and the reader, in that of the Maghrib
    return "".join(b[x - r[0]:y - r[0]].decode("utf8") for x, y in (r[2] if len(r) > 2 else [[r[0], r[1]]]))
OI = [(re.compile(p, re.M), r) for p, r in (
    (r"ms\d+|^!\[\]\([^)\n]*\)$", ""), (r"\n~~", " "),                                           # its own marks; a line that goes on
    (r"\n+### \|\|\|\| \*\* ([^\n]*)\n+(?:# )?", r" \1 "), (r"^### \| (\d+-) *\n+# ", r"\1 "),       # words in bold print inside a sentence; a number at the head of its paragraph
    (r"(?:^# ?)? ?PageV\d+P0*(\d+)", r"\nصفحة \1\n"), (r"^### [|$]+ ?\**\s*(?:\d+ +(?=سورة))?", "\ue001"), (r"^# ?", ""),
    (r"\(\s*@QUR@\d+\s+((?:[^()]|\(\d+\))*?)\s*\)", r"﴿\1﴾"), (r"@QUR@\d+", ""), (r"«\d+»|\(\d+\)", ""),    # an ayah; the numbers of ayahs and of notes
    (r"^\|([^|\n]*)\|\|([^|\n]*)\|$", r"\1 ∗∗∗ \2"), (r" *%~% *", " ∗∗∗ "), (r"(\[[^\]\n]*)\n+(?=[^\[\n]*\])", r"\1 "),      # a verse of poetry; a reference that is broken off
    (r"\s*\*\s*(?=[^﴿﴾\n]*﴾)", "﴾ ﴿"), (r" +([،؛:.؟!»)\]﴾])", r"\1"), (r"([«(\[﴿]) +", r"\1"), (r" {2,}", " "))]
def opened(t):
    """a piece of the open text -> the paragraphs, as clean() gives them; kind "h": a heading. The same rule as atOpen1() in index.html"""
    for p, r in OI: t = p.sub(r, t)
    return [[x[0].replace("\ue001", ""), "h" if x[0].startswith("\ue001") else x[1]] for x in clean(t)]
def tail(id, s):
    """how many characters at the end of a surah's last entry are the next one's introduction"""
    l = INTRO.get(id, {}).get("l"); return l[s + 1][2] if l and s < 114 and l[s + 1] else 0
def named(t):
    """an introduction from the library -> its paragraphs, the headings marked: atNamed() in index.html"""
    P = clean(re.sub(r"(الر_ح_ي_م_)[.)]*\s*(?=\(?س_و_ر_ة)".replace("_", "[\u064b-\u0652]*"), r"\1\n", t, count=1))
    for i, p in enumerate(P):
        b = re.sub("[\u064b-\u0652\u0670]", "", p[0]); w = len(split(b))
        if i < 3 and w <= 6 and re.match(r"\(?(?:بسم الله|سورة)", b) or w <= 5 and re.match(r"(?:من )?(?:أغراض|الأغراض|مقاصد|محتويات)", b): p[1] = "h"
    return P
def head(id, s): return named(raw(id, s - 1)[-1]["text"][-tail(id, s - 1):]) if s > 1 and tail(id, s - 1) else opened(piece(id, s))
def long(id, s):
    """a long tafsir: the entries, each in blocks of a few hundred words; before them the introduction (ayah 0)"""
    B = []; X = raw(id, s) if s else []; i = 0; begin = 0; cur, n, c = [], 0, 0
    if s and tail(id, s): X = [{**x, "text": x["text"][:-tail(id, s)]} if x["text"] == X[-1]["text"] else x for x in X]
    for p in head(id, s) + [None]:
        w = len(split(p[0])) if p else 0
        if cur and (p is None or n + w > 380 and n >= 100 or p[1] == "h" and n >= 60 and cur[-1][1] != "h"): B.append({"s": s, "a": 0, "z": 0, "q": None, "p": cur, "g": [0, 0], "c": c}); cur, n, c = [], 0, 1
        if p: cur.append(p); n += w
    while i < len(X):
        j = i
        while j + 1 < len(X) and X[j + 1]["text"] == X[i]["text"]: j += 1
        a, z = X[i]["ayah"], X[j]["ayah"]; P = clean(X[i]["text"]); i = j + 1; f = FX.get(f"{s}:{a}") if id == "fath" else None
        if f == -1: begin = a; continue
        if begin: a = begin; begin = 0
        if f is not None:
            if f == 0: B.append({"s": s, "a": a, "z": z, "q": None, "p": [], "g": [a, z], "c": 0}); continue
            P = P[f[0]:f[1]]
        cur, n, c = [], 0, 0
        for p in P + [None]:
            w = len(split(p[0])) if p else 0
            if cur and (p is None or n + w > 380 and n >= 100): B.append({"s": s, "a": a, "z": z, "q": None, "p": cur, "g": [a, z], "c": c}); cur, n, c = [], 0, 1
            if p: cur.append(p); n += w
    return B

def blocks(id, s):
    if id in LONG: return long(id, s)
    n = len(QPC[s - 1]); B = []; one = lambda a, p, q=None, z=None: B.append({"s": s, "a": a, "z": z or a, "q": q, "p": p})
    if id == "jalalayn":
        X = {x["ayah"]: x["text"] for x in raw(id, s)}
        for a in range(1, n + 1):                 # an ayah on which nothing is said has no entry: its words are put in (gaps)
            P = [y.strip() for y in X.get(a, "").split("\n") if y.strip()]
            if a == 1 and P and P[0][0] != "﴿" and (len(P) > 1 or s == 1): one(0, [[P.pop(0), "h"]])       # the surah's name and place
            one(a, [[y, ""] for y in P]); marks(B[-1])
    elif id == "gharib":
        for x in raw(id, s): one(x["ayah"], [[y.strip(), ""] for y in x["text"].split("\n") if y.strip()])
    elif id == "siraj":
        for x in raw(id, s):
            if x["translation"].strip(): one(int(x["aya"]), [[y.strip(), "w"] for y in x["translation"].split("\n") if y.strip()])
    elif id == "moyassar":
        for x in raw(id, s): a = int(x["aya"]); one(a, [[y.strip(), ""] for y in x["translation"].split("\n") if y.strip()], [a])
    elif id == "saadi" and TWICE.get(s, [0])[0] == 1: one(0, [[TWICE[s][2], "h"]]); B[-1]["g"] = [0, 0]
    elif id == "saadi":                       # the passages stand in the book before what is said about them; in the recording they are recited piece by piece where they are explained
        g = [0, 0]
        for x in raw(id, s):
            a, z, k = x["from_aya"] or 0, x["to_aya"] or 0, x["type"]; t = [y.strip() for y in x["text"].split("\n") if y.strip()]
            if k == "المقطع": g = [a, z]
            elif k in ("نجوم", "مقدمة المجلد", "خاتمة المجلد") or not any(split(y) for y in t): continue       # the volumes' own openings are not read
            elif k == "مكان نزول السورة" and B: B[-1]["p"] += [[y, "h"] for y in t]
            else: one(a, [[y, "h" if k == "اسم السورة" else ""] for y in t], None, z); B[-1]["g"] = g
        if s in TWICE: B = [b for b in B if b["z"] < TWICE[s][0]]
    if id == "saadi" and s in TWICE:
        for a, z, P in twice(s): one(a, [[y, ""] for y in P], None, z); B[-1]["g"] = [max(1, a - 2), min(n, z + 3)]
    return B

STRIP = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640\u2060\u200b-\u200f]")
LET = set("ابتثجحخدذرزسشصضطظعغفقكلمنهوية"); MAP = {"ٱ": "ا", "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه", "ء": "ا", "ک": "ك"}
# ---------------------------------------------------------------- how a word is heard
VOC = set("ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي")      # the letters of the speech model
NAMES = {"الم": "الف لام ميم", "المص": "الف لام ميم صاد", "الر": "الف لام را", "المر": "الف لام ميم را", "كهيعص": "كاف ها يا عين صاد", "طه": "طا ها", "طسم": "طا سين ميم", "طس": "طا سين",
         "يس": "يا سين", "ص": "صاد", "حم": "حا ميم", "عسق": "عين سين قاف", "ق": "قاف", "ن": "نون"}
OPEN = {2, 3, 7, 10, 11, 12, 13, 14, 15, 19, 20, 26, 27, 28, 29, 30, 31, 32, 36, 38, 40, 41, 42, 43, 44, 45, 46, 50, 68}
def norm(t): return "".join(c if c in VOC else MAP.get(c, "") for c in STRIP.sub("", t))
FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ء": "ا", "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه"})
def said(w, s=0, a=9, opening=False):
    """the letters of a written word as they are read"""
    q = norm(w.replace("آلم", "الم"))
    if "ﷺ" in w: return norm(w.replace("ﷺ", "")) + "صلىاللهعليهوسلم"
    if "ﷻ" in w: return norm(w.replace("ﷻ", "")) + "جلجلاله"
    if opening and s in OPEN and a <= 2 and q in NAMES: return NAMES[q].replace(" ", "")
    if q in ("إلخ", "الخ"): return "إلىآخره"
    return q
def spoken(b):
    """the letters of every word of a block, as they are heard"""
    s = b["s"]; W = []
    for a in b["q"] or []: W += [said(w, s, a, i == 0) for i, w in enumerate(QPC[s - 1][a - 1])]
    for j, (t, k) in enumerate(b["p"]): W += [said(w, s, b["a"], j == 0 and i == 0) for i, w in enumerate(split(t))]
    return W
def written(b):
    W = []
    for a in b["q"] or []: W += QPC[b["s"] - 1][a - 1]
    for t, k in b["p"]: W += split(t)
    return W
# ---------------------------------------------------------------- the text laid on what was heard
import bisect
import numpy as np
def anchors(R, H, k=12):
    """pieces of k letters that stand once in the text and once in what was heard, in the same order in both"""
    def once(S):
        c = {}
        for i in range(len(S) - k + 1): g = S[i:i + k]; c[g] = -1 if g in c else i
        return c
    a, b = once(R), once(H); P = sorted((b[g], a[g]) for g in b if b[g] >= 0 and a.get(g, -1) >= 0); T, pre, tail = [], [], []
    for i, (h, r) in enumerate(P):
        j = bisect.bisect_left(tail, r)
        if j == len(tail): tail.append(r); T.append(i)
        else: tail[j] = r; T[j] = i
        pre.append(T[j - 1] if j else -1)
    out, i = [], T[-1] if T else -1
    while i >= 0: out.append(P[i]); i = pre[i]
    return out[::-1]

def lay(R, H, k=12, A=None):
    """for every letter of the text the place of the same letter in what was heard, or -1"""
    import edlib
    m = np.full(len(R), -1, np.int64)
    for h, r in (anchors(R, H, k) if A is None else A): m[r:r + k] = np.arange(h, h + k)
    ok = np.nonzero(m >= 0)[0]
    if len(ok): keep = np.concatenate([[True], np.diff(m[ok]) > 0]); m[ok[~keep]] = -1; ok = ok[keep]
    P = [(-1, -1)] + [(int(i), int(m[i])) for i in ok] + [(len(R), len(H))]
    for (r0, h0), (r1, h1) in zip(P, P[1:]):
        x, y = R[r0 + 1:r1], H[h0 + 1:h1]
        if not x or not y or len(x) * len(y) > 1e9: continue
        i = j = 0
        for n, c in re.findall(r"(\d+)([=XID])", edlib.align(x, y, mode="NW", task="path")["cigar"]):
            n = int(n)
            if c == "=": m[r0 + 1 + i:r0 + 1 + i + n] = np.arange(h0 + 1 + j, h0 + 1 + j + n)
            if c in "=XI": i += n
            if c in "=XD": j += n
    return m

def sure(m, st):
    """which words are read: enough of their letters are there, or of those of the words around them. m: the letters' places, st: where each word's letters begin"""
    n = len(st) - 1; g = np.concatenate([[0], np.cumsum(m >= 0)]); hit = (g[st[1:]] - g[st[:-1]]).astype(float); ln = np.diff(st).astype(float)
    K = np.ones(5); f = np.convolve(hit, K, "same") / np.maximum(1, np.convolve(ln, K, "same")); own = hit / np.maximum(1, ln)
    # the letters of a word that is not read are found here and there in what is said instead: then they lie far apart
    far = np.zeros(n, bool)
    for w in range(n):
        v = m[st[w]:st[w + 1]]; v = v[v >= 0]
        if len(v) > 1 and v[-1] - v[0] > 2.5 * ln[w] + 4: far[w] = True
    return ((f > .62) | (own > .8)) & (f > .4) & (own > 0) & ~far

def grams(S, k):
    """a number for every piece of k letters"""
    c = np.frombuffer(S.encode("utf-32-le"), np.uint32).astype(np.uint64); n = len(c) - k + 1
    if n < 1: return np.zeros(0, np.uint64)
    h = np.zeros(n, np.uint64)
    for i in range(k): h = h * np.uint64(1099511628211) + c[i:i + n]
    return h
class Index:
    """which surahs of a long book a recording reads"""
    def __init__(self, id, k=18):
        self.k = k; H, S = [], []
        for s in surahs(id): h = grams("".join(l.translate(FOLD) for b in blocks(id, s) for l in spoken(b)), k); H.append(h); S.append(np.full(len(h), s, np.int16))
        H, S = np.concatenate(H), np.concatenate(S); o = np.argsort(H, kind="stable"); H, S = H[o], S[o]; one = np.ones(len(H), bool); one[1:] &= H[1:] != H[:-1]; one[:-1] &= H[1:] != H[:-1]; self.H, self.S = H[one], S[one]
    def surahs(self, heard):
        """the first and the last surah: pieces that stand in the book only once, many of them"""
        h = np.unique(grams(heard, self.k)); i = np.minimum(np.searchsorted(self.H, h), len(self.H) - 1); n = np.bincount(self.S[i[self.H[i] == h]], minlength=115); top = int(n.argmax())
        if n[top] < 20: return None
        a = z = top; ok = lambda s: n[s] >= 25
        while a > 0 and ok(a - 1): a -= 1
        while z < 114 and ok(z + 1): z += 1
        return a, z, n
class Follow:
    """the words of a text as they come in what was heard (H), with what is recited in between.
       T: [(block, "t", word)...], L: their letters; q(block before, block after) -> the ayahs that may be recited there: [(ayah, word, letters)...].
       What is found is put in: (block, "q", (ayah, word)); words of the text that are said once more: (block, "t", word) again"""
    def __init__(self, T, L, H, q, A=None, log=None, turns=9, put=None):
        import edlib
        self.log = log or (lambda *a: None); T, L = list(T), list(L); self.again = 0; self.put = list(put or [0] * len(T)); n_put = max(self.put, default=0)      # put: which piece that was put in a word belongs to
        for turn in range(turns):
            R = "".join(L); st = np.concatenate([[0], np.cumsum([len(x) for x in L])]); m = lay(R, H, A=A if turn == 0 else None); ok = sure(m, st)
            lo = [-1] * len(L); hi = [-1] * len(L); W = np.nonzero(ok)[0]
            for w in W: v = m[st[w]:st[w + 1]]; v = v[v >= 0]; lo[w], hi[w] = int(v[0]), int(v[-1])
            self.T, self.L, self.m, self.st, self.ok, self.lo, self.hi, self.H = T, L, m, st, ok, lo, hi, H
            if turn == turns - 1: break
            drop = self.vain(ok)
            if drop: T = [x for i, x in enumerate(T) if i not in drop]; L = [x for i, x in enumerate(L) if i not in drop]; self.put = [x for i, x in enumerate(self.put) if i not in drop]; continue
            add = []; pw, ph = -1, -1
            for w in list(W) + [len(L)]:
                h0, h1 = ph + 1, lo[w] if w < len(L) else len(H); x = H[h0:h1]
                if len(x) >= 6:                                                        # what is said between two words of the text
                    a = T[pw] if pw >= 0 else None; b = T[w] if w < len(L) else None; C = [(c[:2], c[2]) for c in q(a and a[0], b and b[0], len(x))]
                    e = max(0, pw - 60); G = [(T[y], L[y]) for y in range(e, min(len(T), pw + 25))]; best = None
                    for kind, Z in (("q", C), ("g", G)):
                        z = "".join(c[1] for c in Z); cs = np.concatenate([[0], np.cumsum([len(c[1]) for c in Z])])
                        if not z: continue
                        r = edlib.align(x, z, mode="HW", task="locations"); d = r["editDistance"]; z0, z1 = r["locations"][-1 if kind == "g" else 0]; z0 = z0 or 0; lim = .2 if len(x) < 12 else .34 if len(x) < 30 else .45
                        if kind == "g": lim = min(lim, .3)
                        if d > lim * len(x) or best and d >= best[0] - .06 * len(x): continue
                        i0 = int(np.searchsorted(cs, z0 + 1e-9, "right")) - 1; i1 = int(np.searchsorted(cs, z1 + 1)) - 1
                        if cs[i0 + 1] - z0 < .5 * len(Z[i0][1]): i0 += 1
                        if z1 + 1 - cs[i1] < .5 * len(Z[i1][1]): i1 -= 1
                        if i1 >= i0: best = (d, kind, Z[i0:i1 + 1])
                    if not best and len(x) > 45 and C:       # something else is said before or after what is recited (the reader's own opening of a sitting): the stretch that the two share
                        z = "".join(c[1] for c in C); cs = np.concatenate([[0], np.cumsum([len(c[1]) for c in C])]); A_ = anchors(z, x, 9)
                        if len(A_) > 16 and A_[-1][0] - A_[0][0] > 24:
                            i0 = max(0, int(np.searchsorted(cs, A_[0][1] + 1e-9, "right")) - 1 - (3 if A_[0][0] > 12 else 0)); i1 = min(len(C) - 1, int(np.searchsorted(cs, A_[-1][1] + 9)) - 1 + 2); best = (0, "q", C[i0:i1 + 1])
                    if best:
                        bl = a[0] if a else b[0] if b else 0
                        # between two entries: what is recited belongs to the one that follows, when it is of its ayah
                        add.append((pw + 1, a, b, best))
                pw, ph = w, hi[w] if w < len(L) else ph
            if not add: break
            for at, a, b, (d, kind, Z) in reversed(add):
                if kind == "q": E = [((b[0] if b and a and b[0] != a[0] and self.home(b[0], c[0][0]) else a[0] if a else b[0]), "q", c[0]) for c in Z]
                else: E = [c[0] for c in Z]; self.again += len(E)
                E = E if kind == "g" else [(max(x[0] for x in E[:n + 1]), x[1], x[2]) for n, x in enumerate(E)]
                n_put += 1; T[at:at] = E; L[at:at] = [c[1] for c in Z]; self.put[at:at] = [n_put] * len(E)
    def home(self, block, ayah): return True
    def vain(self, ok):
        """of each piece that was put in: the words before the first and after the last that is heard"""
        P = {}; out = set()
        for i, p in enumerate(self.put):
            if p: P.setdefault(p, []).append(i)
        for v in P.values():
            h = [i for i in v if ok[i]]; out |= set(v) if not h else {i for i in v if i < h[0] or i > h[-1]}
        return out
    def left(self, n=9):
        """what is said and stands nowhere: [from, to, the word before]"""
        out = []; ph, pw = -1, -1
        for w in list(np.nonzero(self.ok)[0]) + [len(self.L)]:
            a, b = ph + 1, self.lo[w] if w < len(self.L) else len(self.H)
            if b - a >= n: out.append((a, b, pw))
            if w < len(self.L): pw, ph = w, self.hi[w]
        return out
    def unread(self):
        """runs of text that is not read: [first word, one after the last]"""
        out = []; i = 0; n = len(self.ok)
        while i < n:
            if self.ok[i]: i += 1; continue
            j = i
            while j < n and not self.ok[j]: j += 1
            out.append((i, j)); i = j
        return out

class Book:
    """a book, or the part of it that a file has: its blocks, words and letters, and what may be recited near a block"""
    def __init__(self, id, S):
        self.id = id; self.B = [b for s in S for b in blocks(id, s)]; self.key = []; self.T, self.L = [], []; k = {}
        for bi, b in enumerate(self.B):
            k[b["s"]] = k.get(b["s"], -1) + 1; self.key.append((b["s"], k[b["s"]])); q = b["q"]; b["q"] = None
            if id == "moyassar":                      # every ayah is recited before what is said about it, also where that is the same for a few of them
                for i in range(len(QPC[b["s"] - 1][b["a"] - 1])): self.T.append((bi, "q", ((b["s"], b["a"]), i))); self.L.append(self.letters(b["a"], i, b["s"]))
            for i, l in enumerate(spoken(b)): self.T.append((bi, "t", i)); self.L.append(l.translate(FOLD))
        self.Z = {}
    def part(self, b0, b1): self.lim = (b0, b1); k = [i for i, x in enumerate(self.T) if b0 <= x[0] <= b1]; return [self.T[i] for i in k], [self.L[i] for i in k]
    def letters(self, a, i, s): return said(QPC[s - 1][a - 1][i], s, a, i == 0).translate(FOLD)
    def near(self, x, y, long=0):
        B = self.B; lo = B[x if x is not None else self.lim[0]]; hi = B[y if y is not None else self.lim[1]]; s = lo["s"]; n = len(QPC[s - 1]); same = hi["s"] == s
        if not s: return [] if same else self.ayahs(hi["s"], 1, min(len(QPC[hi["s"] - 1]), 8))
        a0 = (lo.get("g") or [lo["a"]])[0] or 1; a1 = max((lo.get("g") or [0, lo["z"] + 8])[1], (hi.get("g") or [0, hi["z"] + 8])[1] if same else n); long = self.id in LONG and long > 45
        if long: a1 = max(a1, a0 + 80)               # a whole passage of the surah is recited, then explained ayah by ayah
        o = self.ayahs(s, max(1, a0 - 1), min(n, a1 + 1))
        if long and not same: o = o + self.ayahs(hi["s"], 1, min(len(QPC[hi["s"] - 1]), hi["z"] + 80))      # and so is the beginning of the next surah
        return o
    def ayahs(self, *k):
        if k not in self.Z: s, a, z = k; self.Z[k] = [((s, x), i, self.letters(x, i, s)) for x in range(a, z + 1) for i in range(len(QPC[s - 1][x - 1]))]
        return self.Z[k]
    def name(self, t):
        if t[1] == "q": return QPC[t[2][0][0] - 1][t[2][0][1] - 1][t[2][1]] + f"<{t[2][0][1]}>"
        if not hasattr(self, "W"): self.W = {}
        if t[0] not in self.W: self.W[t[0]] = written(self.B[t[0]])
        return self.W[t[0]][t[2]]
    def extent(self, H, k=14):
        """which blocks of the whole book a file reads"""
        R = "".join(self.L); A = anchors(R, H, k)
        if len(A) < 5: return None                   # nothing of the book: its introduction
        r = np.array([x[1] for x in A]); m = np.median(r); r = r[np.abs(r - m) < 1.3 * len(H)]; st = np.cumsum([0] + [len(x) for x in self.L])
        # single pieces that lie far from the rest at either end are chance
        while len(r) > 40 and r[8] - r[0] > 900: r = r[1:]
        while len(r) > 40 and r[-1] - r[-9] > 900: r = r[:-1]
        w = lambda x: self.T[int(np.searchsorted(st, x, "right")) - 1][0]; return w(int(r[0])), w(int(r[-1]))
    def follow(self, H, b0, b1, log=None):
        T, L = self.part(b0, b1); F = Follow(T, L, H, self.near, log=log)
        if self.id == "jalalayn":                 # the words of the ayahs that the digital text leaves out and that were not found by themselves
            finish(F); have = {(x[2][0], x[2][1]) for x in F.T if x[1] == "q"}; T, L, put = [], [], []; G = {}; g_ = {}
            for s in {b["s"] for b in self.B[b0:b1 + 1]}: G.update({(s, bi): g for bi, g in gaps(self.id, s).items()})
            for bi in range(b0, b1 + 1):
                s, a = self.B[bi]["s"], self.B[bi]["a"]
                for pos, x, y in G.get(self.key[bi], []): g_.setdefault(bi, {}).setdefault(pos, []).extend(((s, a), j) for j in range(x, y + 1) if ((s, a), j) not in have)
            def fill(bi, upto):
                for p in sorted(p for p in g_.get(bi, {}) if p <= upto):
                    for z in g_[bi].pop(p): T.append((bi, "q", z)); L.append(self.letters(z[0][1], z[1], z[0][0])); put.append(0)
            cur = b0
            for e, l, p in zip(F.T, F.L, F.put):
                while cur < e[0]: fill(cur, 1e9); cur += 1
                if e[0] == cur and e[1] == "t": fill(cur, e[2])
                T.append(e); L.append(l); put.append(p)
            while cur <= b1: fill(cur, 1e9); cur += 1
            F = Follow(T, L, H, self.near, log=log, put=put)
        return finish(F)

def finish(F):
    """the last look: what was put in and is not heard goes out again"""
    drop = F.vain(F.ok)
    if drop:
        k = [i for i in range(len(F.T)) if i not in drop]; F.T = [F.T[i] for i in k]; F.L = [F.L[i] for i in k]; F.put = [F.put[i] for i in k]; F.ok = F.ok[k]; F.lo = [F.lo[i] for i in k]; F.hi = [F.hi[i] for i in k]
    return F

def gaps(id, s):
    """Al-Jalalayn: the digital text leaves out the words of an ayah on which nothing is said; the book has them, and they are read. For every block: [(before which word of its text, first and last word of the ayah), ...].
       The words of the ayah are laid on the bracketed words of the text, as many as go in order, rather those that follow each other"""
    import edlib
    out = {}; key = lambda w: re.sub(r"(.)\1+", r"\1", skel(re.sub("ة|ه$", "ت", STRIP.sub("", w))).replace("ص", "س")) or norm(w).translate(FOLD)
    for bi, b in enumerate(blocks(id, s)):
        if not b["a"]: continue
        Q = [w for w in QPC[s - 1][b["a"] - 1] if not w.startswith("#")]; A = [key(w) for w in Q]; X = []; pos = 0; O = {}         # O: the words out of brackets; X: [letters, its place in the text, where its bracket begins]
        for t, _ in b["p"]:
            for m in re.finditer(r"﴿([^﴾]*)﴾|([^﴿]+)", t):
                W = split(m[0])
                if m[1] is not None: X += [(key(w), pos + k, pos, norm(w).translate(FOLD)) for k, w in enumerate(W)]
                else: O.update((pos + k, key(w)) for k, w in enumerate(W))
                pos += len(W)
        n, m = len(A), len(X); V = np.zeros((n + 1, m + 1), np.int32); C = np.zeros((n + 1, m + 1), np.int32)      # V: the best from here on, C: when these two go together
        near = lambda x, y: x == y or len(x) > 3 and len(y) > 3 and (x in y or y in x) and abs(len(x) - len(y)) < 3
        for i in range(n - 1, -1, -1):
            for j in range(m - 1, -1, -1):
                if near(A[i], X[j][0]): C[i, j] = max(2 + V[i + 1, j + 1], 3 + C[i + 1, j + 1] if C[i + 1, j + 1] else 0)
                V[i, j] = max(V[i + 1, j], V[i, j + 1], C[i, j])
        i = j = 0; hit = [None] * n; go = False
        while i < n and j < m:
            if C[i, j] and (go or C[i, j] == V[i, j]): hit[i] = j; go = bool(C[i + 1, j + 1]) and C[i, j] == 3 + C[i + 1, j + 1]; i += 1; j += 1
            elif V[i + 1, j] >= V[i, j + 1]: i += 1; go = False
            else: j += 1; go = False
        G = []; i = 0
        while i < n:
            if hit[i] is not None: i += 1; continue
            k = i
            while k < n and hit[k] is None: k += 1
            if k == n: at = pos
            else: x = X[hit[k]]; at = x[1] if i and hit[i - 1] is not None and X[hit[i - 1]][2] == x[2] else x[2]
            w = i                                     # a few words that stand there without the brackets are not missing
            if k - i < 5:
                for p in range(max(0, at - (k - i) - 5), min(pos, at + (k - i) + 2)):
                    if w < k and O.get(p) == A[w]: w += 1
            if k - i < 3 and w < k:                   # nor is a word that the text writes otherwise in the same place
                j0, j1 = (hit[i - 1] + 1 if i else 0), (hit[k] if k < n else m); U = [x[3] for x in X[j0:j1]]
                if all(any(2 * edlib.align(norm(q).translate(FOLD), u)["editDistance"] <= max(len(norm(q)), len(u)) for u in U) for q in Q[i:k]): w = k
            if w < k: G.append((at, i, k - 1))
            i = k
        if G: out[bi] = G
    return out

def units(F, hf, qa, qb, fr=None):
    """the words that are read, in pieces that can be laid on the sound one by one: [[first frame, last frame, [places in F.T]], ...].
       hf: the frame of every letter heard, qa, qb: where the voice is silent; a word that was not heard goes along when something like it was said there"""
    import edlib
    n = len(F.T); fr = fr or 4.5; W = [i for i in range(n) if F.ok[i]]; take = set(W); cut = set()                       # cut: something else is said before this word
    for p, q in zip([-1] + W, W + [n]):
        h0, h1 = (F.hi[p] + 1 if p >= 0 else 0), (F.lo[q] if q < n else len(F.H)); x = F.H[h0:h1]; run = [i for i in range(p + 1, q) if F.L[i]]; y = "".join(F.L[i] for i in run); used = False
        if run and x:
            sim = 1 - edlib.align(y, x, mode="NW", task="distance")["editDistance"] / max(len(x), len(y)); room = (hf[h1] if h1 < len(hf) else hf[-1] + 20) - (hf[h0 - 1] if h0 else 0)
            if sim >= .4 and room >= .5 * fr * len(y): take |= set(run); used = True
        if len(x) >= 7 and not used: cut.add(q)
    S = sorted(take); U = []; cur = []; f0 = None
    def place(w, side):                                                       # the frame of a word's first or last letter, if it was heard
        return (hf[F.lo[w]] if side == 0 else hf[F.hi[w]]) if F.ok[w] else None
    for w in S:
        if cur:
            p = cur[-1]; a, b = place(p, 1), place(w, 0); br = None
            if a is not None and b is not None and b > a:
                i = int(np.searchsorted(qb, a)); C = [(max(int(qa[k]), a), min(int(qb[k]), b)) for k in range(i, min(len(qa), i + 40)) if qa[k] < b]; C = [c for c in C if c[1] - c[0] >= (8 if len(cur) > 6 else 14)]
                c = max(C, key=lambda c: c[1] - c[0]) if C else None; gone = any(k in cut for k in range(p + 1, w + 1))
                if gone:
                    h0, h1 = F.hi[p] + 1, F.lo[w]; i0, i1 = int(hf[h0]), int(hf[h1 - 1]) if h1 > h0 else int(hf[h0]); br = (min(a + 14, max(a + 2, i0 - 1)), max(b - 14, min(b - 1, i1 + 2)))
                elif c: m = (c[0] + c[1]) // 2; br = (min(m, c[0] + 14), max(m, c[1] - 14))
                elif len(cur) >= 45 or (len(cur) > 3 and hf[F.lo[w]] - f0 > 1500): m = (a + b) // 2 if b - a > 1 else a + 1; br = (m, m)
            if br: U.append([int(f0), int(br[0]), cur]); cur, f0 = [], br[1]
        if not cur and f0 is None: a = place(w, 0); f0 = max(0, (a if a is not None else 0) - 20)
        cur.append(w)
    if cur: a = place(cur[-1], 1); U.append([int(f0), int((a if a is not None else hf[-1]) + 25), cur])
    return U
