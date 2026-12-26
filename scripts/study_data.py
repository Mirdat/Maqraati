#!/usr/bin/env python3
"""Data of the study panel in the Tafsir tab, made from open sources:

  data/st/tj/<surah>.json   where each tajweed ruling stands: quran-ws/quran-tajweed (CC BY 4.0)
  data/st/imla.json         the words in everyday spelling, without marks, for the search: quran-ws/quran-text (CC BY 4.0)
  data/st/surah.json        facts and counts of each surah, counted here from the text of the Madinah mushaf;
                            roots: Quranic Arabic Corpus (GNU GPL, corpus.quran.com) as corrected in mustafa0x/quran-morphology;
                            ayah counts of the six schools: quran-ws/qiraat-ayah-map (CC BY 4.0)

usage: study_data.py <folder of the source files> ; they are named below
"""
import json, re, sys, collections, difflib, os

SRC = sys.argv[1]; OUT = "data/st"
J = lambda f: json.load(open(os.path.join(SRC, f), encoding="utf8"))
Q = json.load(open("quran.json", encoding="utf8")); T = Q["t"]
H = J("hafs.json"); W0 = H["words"]; AST = H["ayah_starts"]; IM = H["rasm_imlai"]
KEYS = [(s, a) for s in range(1, 115) for a in range(1, len(T[s - 1]) + 1)]
G = {k: i for i, k in enumerate(KEYS)}

# ---------- the words of an ayah as the panel shows them. The same rule as stWords() in index.html ----------
OPEN = str.maketrans({"\u0657": "\u08f0", "\u065e": "\u08f1", "\u0656": "\u08f2"})   # the open tanween, as newer fonts write it
LET = re.compile("[\u0621-\u064a\u0671]")
def ref(s, a):
    g = G[(s, a)]; return W0[AST[g]:AST[g + 1] if g + 1 < len(AST) else len(W0)]
def raw(s, a):
    return [w for w in (x.strip("\u06de\u06e9") for x in T[s - 1][a - 1].translate(OPEN).split()) if LET.search(w)]
FIX = {}
for s, a in KEYS:
    if len(raw(s, a)) != len(ref(s, a)): FIX[f"{s}:{a}"] = ref(s, a)
def words(s, a): return FIX.get(f"{s}:{a}") or raw(s, a)
for s, a in KEYS: assert len(words(s, a)) == len(ref(s, a)), (s, a)

# ---------- tajweed ----------
HK = ["madd-tabee-kalimi", "madd-iwad", "madd-silah-sughra", "madd-silah-kubra", "madd-badal", "madd-muttasil", "madd-munfasil",
      "madd-lazim-kalimi-muthaqqal", "madd-lazim-kalimi-mukhaffaf", "madd-lazim-harfi", "madd-arid-lissukoon", "leen", "seven-alefs",
      "izhar-halqi", "idgham-bi-ghunnah", "idgham-bila-ghunnah", "iqlab", "ikhfa-haqiqi", "izhar-mutlaq",
      "izhar-shafawi", "ikhfa-shafawi", "idgham-shafawi", "noon-mushaddadah", "meem-mushaddadah",
      "qalqalah-sughra", "qalqalah-mutatarrifa", "qalqalah-kubra", "laam-shamsiyyah", "suqut-hamzat-al-wasl", "silent-letter",
      "lam-jalalah-tafkheem", "lam-jalalah-tarqeeq", "raa-tafkheem", "raa-tarqeeq", "raa-either-permissible",
      "mutamathilain-idgham-kamil", "mutajanisain-idgham-naqis", "mutaqaribain-idgham-kamil",
      "laam-qamariyyah", "sakt", "imalah", "ishmam", "tashil", "seen", "sad-seen", "madd-tabee-harfi", "hamzat-al-wasl-first",
      "mutajanisain-idgham-kamil", "madd-saqit", "sakt-or-idgham", "madd-arid-waqf", "madd-leen-waqf", "raa-tafkheem-waqf-tarqeeq", "raa-tarqeeq-waqf-tafkheem", "raa-tarqeeq-waqf-either"]
HI = {h: i for i, h in enumerate(HK)}
def hid(rule):
    h, no = rule.rsplit(".", 1)
    if h == "mutamathilain-idgham-kamil" and int(no) >= 32: h = "mutajanisain-idgham-kamil"      # dal in ta, dhal in za, ta in ta', ta in dal, ba in mim, tha in dhal
    for x in ("izhar-halqi", "idgham-bi-ghunnah", "idgham-bila-ghunnah", "iqlab", "ikhfa-haqiqi"):
        if h in (x + "-noon", x + "-tanween"): h = x
    if h.startswith("leen-"): h = "leen"
    if h.startswith("seven-alefs"): h = "seven-alefs"
    if h.endswith("-shafawi-meem"): h = h[:-5]
    return HI.get(h, -1)
AN = J("ann.json"); ED = J("ed.json")["ayahs"]; RID = [hid(r) for r in AN["ruleIds"]]
EXTRA = {   # rulings of Hafs that stand at single places: the sign that marks the word
    "18:1": ("\u06dc", "sakt"), "36:52": ("\u06dc", "sakt"), "75:27": ("\u06dc", "sakt"), "83:14": ("\u06dc", "sakt"), "69:28": ("\u06dc", "sakt-or-idgham"),
    "11:41": ("\u065c", "imalah"), "12:11": ("\u06ec", "ishmam"), "41:44": ("\u06ec", "tashil"), "2:245": ("\u06dc", "seen"), "7:69": ("\u06dc", "seen"), "52:37": ("\u06dc", "sad-seen")}
QAM = re.compile("^(?:[وفبكل]?[\u064e\u0650]?)(\u0671\u0644\u06e1)|^(\u0671\u0644\u06e1)")
MADD2 = {HI[h] for h in ("madd-tabee-kalimi", "madd-silah-sughra")}; LONG = {HI[h] for h in HK if h.startswith("madd-")} - MADD2 - {HI["madd-iwad"]} | {HI["seven-alefs"]}
TWO = {HI[h] for h in ("izhar-halqi", "idgham-bi-ghunnah", "idgham-bila-ghunnah", "iqlab", "ikhfa-haqiqi", "izhar-mutlaq", "izhar-shafawi", "ikhfa-shafawi", "idgham-shafawi")}
def tidy(L, w):
    """one name for each letter: what is stronger takes the place of what it is made from"""
    R = set(); at = lambda x: {(x[0], j) for j in range(x[2], x[3])}
    cover = lambda ids, x: any(y[1] in ids and at(y) & at(x) for y in L)
    for x in L:
        i, h, a, b = x; W = w[i]
        if h in MADD2 and cover(LONG, x): continue
        if h >= 100 and h - 100 not in (HI["idgham-bi-ghunnah"], HI["idgham-shafawi"]): continue      # what the noon runs into keeps its own sound, unless both are hummed
        if h == HI["mutamathilain-idgham-kamil"] and cover({HI["lam-jalalah-tafkheem"], HI["lam-jalalah-tarqeeq"], HI["idgham-bi-ghunnah"], HI["idgham-shafawi"], HI["noon-mushaddadah"], HI["meem-mushaddadah"]}, x): continue
        if h == HI["madd-tabee-kalimi"] and i + 1 < len(w) and w[i + 1][0] == "\u0671" and not re.sub("ا\u0652", "", re.sub("[\u064b-\u0651\u0653-\u0670\u06d6-\u06ed]", "", W[b:])).strip("\u0640\u06e1"): h = HI["madd-saqit"]      # a madd that meets the sukun of the next word is not read
        if h in (HI["noon-mushaddadah"], HI["meem-mushaddadah"]) and cover({HI["idgham-bi-ghunnah"] + 100, HI["idgham-shafawi"] + 100}, x): continue
        if h == HI["raa-tafkheem"] and cover({HI["imalah"]}, x): h = HI["raa-tarqeeq"]      # majraaha: bent towards the kasrah, so light
        if h in TWO:                                                                      # the noon, the meem or the tanween alone, without the letter after it
            e = a + 1
            while e < b and not LET.match(W[e]): e += 1
            if not LET.match(W[a]): e = b
            b = e
        R.add((i, h, a, b))
    return R
# ---------- what the source leaves out, and what a stop changes: worked out here from the letters ----------
MK = "\u064b-\u065f\u0670\u06d6-\u06ed\u08f0-\u08f2\u0640"; LS = "\u0621-\u063a\u0641-\u064a\u0671"
VOW = re.compile("[\u064b-\u0650\u08f0-\u08f2]"); TANW = re.compile("[\u064b-\u064d\u08f0-\u08f2]"); HAMZA = set("ءأإؤئآ"); PAUSE = re.compile("[\u06d6\u06d7\u06d8\u06da\u06db]")      # signs where a stop is good: صلى قلى م ج and the three dots
def letters(x):
    """the letters of a word with what stands on them: [place, letter, marks]; a hamza on the line between two letters is a letter"""
    R = []
    for m in re.finditer(f"([{LS}])([{MK}]*)|(\u0640?\u0654)([{MK}]*)", x):
        if m.group(1): 
            mk = m.group(2); k = re.search("[\u0640]?\u0654", mk)
            if k and m.group(1) not in "وىيا" or k and "\u0640" in k.group(0): R.append([m.start(), m.group(1), mk[:k.start()]]); R.append([m.start() + 1 + k.start(), "ء", mk[k.end():]])
            else: R.append([m.start(), "ء" if k else m.group(1), mk])
        else: R.append([m.start(), "ء", m.group(4)])
    return R
def begins(x):
    L = letters(x); return "ء" if L[0][1] in HAMZA else L[0][1]
def follow(c):      # the ruling of a noon without a vowel before this letter
    return None if c == "\u0671" else "izhar-halqi" if c in "ءهعحغخ" else "idgham-bi-ghunnah" if c in "ينمو" else "idgham-bila-ghunnah" if c in "لر" else "iqlab" if c == "ب" else "ikhfa-haqiqi"
MADDS = {HI[h] for h in HK if h.startswith("madd-")} | {HI["seven-alefs"], HI["imalah"]}
def more(L, w, k):
    has = lambda i, a, b, ids: any(y[0] == i and y[1] in ids and y[2] < b and a < y[3] for y in L)
    for i, x in enumerate(w):
        nx = w[i + 1] if i + 1 < len(w) else None; hz = nx and begins(nx) == "ء"; P = letters(x)
        # a madd of its own small letter, or of a waw or ya written for an alif: الصلوٰة، داوۥد، النبيـۧن، يحيۦ
        for m in re.finditer("\u0670|(?<=\u064f)\u06e5|(?<=\u0650)\u0640?[\u06e6\u06e7](?!\u064e)|(?<=\u0650)[يى](?![\u064b-\u0652\u06e1\u08f0-\u08f2\u0670\u0654])", x):
            a, b = m.span(); base = max(p[0] for p in P if p[0] <= a) if x[a] == "\u0670" else a
            if x[base] not in "وىي": base = a
            while b < len(x) and x[b] == "\u0653": b += 1
            if has(i, base, b, MADDS): continue
            for y in [y for y in L if y[0] == i and y[1] in (HI["leen"], HI["silent-letter"]) and y[2] < b and base < y[3]]: L.discard(y)
            rest = [p for p in P if p[0] >= b and not (p[1] == "ا" and "\u0652" in p[2])]; before = [p for p in P if p[0] < base]
            h = "madd-muttasil" if rest and rest[0][1] in HAMZA else "madd-munfasil" if not rest and hz and "\u0653" in x[a:b] else "madd-saqit" if not rest and nx and nx[0] == "\u0671" else "madd-badal" if before and before[-1][1] in HAMZA else "madd-tabee-kalimi"
            L.add((i, HI[h], base, b))
        # the sign of iqlab, and a tanween on a hamza: سبإۭ، نبإ
        m = TANW.search(x) or re.search("[\u06e2\u06ed]", x)
        if m and nx:
            r = follow(begins(nx)); e = m.start()
            if r and not has(i, e, e + 1, TWO):
                L.add((i, HI[r], e, e + 1))
                if r == "idgham-bi-ghunnah": q = letters(nx)[0]; L.add((i + 1, HI[r] + 100, q[0], q[0] + 1 + len(q[2])))
        # the ra: by its own vowel, or by what comes before it; at the end of an ayah and at a sign to stop, also as it sounds in a stop
        for n, (p, c, mk) in enumerate(P):
            if c != "ر" or "\u065c" in x: continue      # not the bent ra of مجرىٰها
            if x.startswith("ال") and "\u0653" in x: L.add((i, HI["raa-tafkheem"], p, p + 1)); continue      # الر: its name is «را»
            e = p + 1; pv = P[n - 1] if n else None; last = n + 1 == len(P) or n + 2 == len(P) and P[n + 1][1] in "اى" and TANW.search(mk)
            v = VOW.search(mk); low = v and v.group(0) in "\u0650\u064d\u08f2"
            def still():      # without a vowel: from the letter before it
                if n == 0: return "raa-tafkheem"
                pm = VOW.search(pv[2])
                if pm is None and pv[1] in "يى" and ("\u06e1" in pv[2] or n > 1 and "\u0650" in P[n - 2][2]): return "raa-tarqeeq"
                if pm is None:
                    if pv[1] in "اوى\u0671" or n < 2: return "raa-tafkheem"
                    q = VOW.search(P[n - 2][2]); return "raa-either-permissible" if q and q.group(0) == "\u0650" and pv[1] in "خصضغطقظ" else "raa-tarqeeq" if q and q.group(0) == "\u0650" and P[n - 2][1] != "\u0671" else "raa-tafkheem"
                if pm.group(0) != "\u0650" or n >= 2 and P[n - 2][1] == "\u0671" and n == 1: return "raa-tafkheem"
                z = P[n + 1] if n + 1 < len(P) else None
                if not v and z and z[1] in "خصضغطقظ": return "raa-either-permissible" if VOW.search(z[2]) and VOW.search(z[2]).group(0) in "\u0650\u064d\u08f2" else "raa-tafkheem"
                return "raa-tarqeeq"
            h = ("raa-tarqeeq" if low else "raa-tafkheem") if v else still()
            if v and last and (i + 1 == len(w) or PAUSE.search(x)) and not TANW.search(mk[:0]):
                if not (v.group(0) in "\u064b\u08f0"):      # a tanween with fathah is read as an alif in a stop, and stays heavy
                    st = "raa-either-permissible" if k in ("54:16", "54:18", "54:21", "54:30", "54:37", "54:39", "89:4") else still()      # ونذر، يسر
                    if st == "raa-either-permissible" and h == "raa-tarqeeq": h = "raa-tarqeeq-waqf-either"
                    if st != h and st != "raa-either-permissible": h = "raa-tafkheem-waqf-tarqeeq" if h == "raa-tafkheem" else "raa-tarqeeq-waqf-tafkheem"
            RAA.append((k, i, x, h, [HK[y[1]] for y in L if y[0] == i and HK[y[1] % 100].startswith("raa") and y[2] <= p < y[3]]))
            for y in [y for y in L if y[0] == i and HK[y[1] % 100].startswith("raa") and y[2] <= p < y[3]]: L.discard(y)
            L.add((i, HI[h], p, e))
        # a stop on a word: the madd or the soft letter before its last letter grows, and the last letter bounces
        if len(P) > 1 and (i + 1 == len(w) or PAUSE.search(x)):
            q, z = P[-1], P[-2]
            for y in [y for y in L if y[0] == i and y[1] == HI["madd-arid-lissukoon"] and has(i, y[2], y[3], {HI["madd-lazim-kalimi-muthaqqal"], HI["madd-lazim-kalimi-mukhaffaf"]})]: L.discard(y)      # جآنّ keeps its six
            for y in [y for y in L if y[0] == i and y[1] in (HI["madd-tabee-kalimi"], HI["leen"], HI["madd-badal"]) and y[2] < q[0] and y[3] > z[0]]:
                if VOW.search(q[2]) and not re.search("[\u064b\u08f0]", q[2]) and q[1] != "ا":
                    L.discard(y); L.add((i, HI["madd-leen-waqf" if y[1] == HI["leen"] else "madd-arid-lissukoon" if i + 1 == len(w) else "madd-arid-waqf"], y[2], y[3]))
            if q[1] in "قطبجد" and VOW.search(q[2]) and not re.search("[\u064b\u08f0]", q[2]) and not has(i, q[0], q[0] + 1, {HI["qalqalah-kubra"]}): L.add((i, HI["qalqalah-kubra"], q[0], q[0] + 1))
    return L
RAA = []
os.makedirs(OUT + "/tj", exist_ok=True); tot = 0; size = 0
for s in range(1, 115):
    out = []
    for a in range(1, len(T[s - 1]) + 1):
        k = f"{s}:{a}"; e = ED[k]; w = words(s, a); mine = []; pos = []
        for i, x in enumerate(w):
            for j, c in enumerate(x): mine.append(c); pos.append((i, j))
        et = e.translate(OPEN); A = [(c, i) for i, c in enumerate(et) if c not in " \u06de\u06e9"]
        mp = {}
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [c for c, _ in A], mine, autojunk=False).get_opcodes():
            if op == "equal":
                for d in range(i2 - i1): mp[A[i1 + d][1]] = pos[j1 + d]
        L = set()
        for sp in AN["spans"].get(k, []):
            h = RID[sp[2]]
            if h < 0: continue
            f0, f1 = (sp[3], sp[4]) if len(sp) > 3 else (sp[0], sp[1])
            P = [mp[i] for i in range(f0, f1) if i in mp]
            if not P: continue
            by = {}
            for i, j in P: by.setdefault(i, []).append(j)
            for n, i in enumerate(sorted(by)): L.add((i, h + (100 if n else 0), min(by[i]), max(by[i]) + 1))   # 100: the letter of the next word that it runs into
        for i, x in enumerate(w):
            m = QAM.match(x)
            if m: g = 1 if m.group(1) else 2; L.add((i, HI["laam-qamariyyah"], m.start(g) + 1, m.end(g)))
        if k in EXTRA:
            sign, h = EXTRA[k]; i = next(i for i, x in enumerate(w) if sign in x); j = w[i].index(sign)
            while j and not LET.match(w[i][j]): j -= 1
            L.add((i, HI[h], j, j + 1))
        if a == 1 and s in (10, 11, 12, 13, 14, 15, 19, 20, 26, 27, 28, 36) + tuple(range(40, 47)):      # the names of these five letters have a madd of two counts
            for j, c in enumerate(w[0]):
                if c in "حيطهر": L.add((0, HI["madd-tabee-harfi"], j, j + 1))
        if w[0][0] == "\u0671": L.add((0, HI["hamzat-al-wasl-first"], 0, 1))
        L = more(tidy(L, w), w, k); out.append([v for t in sorted(L) for v in t]); tot += len(L)
    json.dump(out, open(f"{OUT}/tj/{s}.json", "w"), separators=(",", ":")); size += os.path.getsize(f"{OUT}/tj/{s}.json")
print("tajweed", tot, "places,", size // 1024, "KB; words set by hand in", list(FIX))

# ---------- search text ----------
QW = json.load(open("data/qpc_words.json", encoding="utf8"))      # five ayahs have no everyday spelling there: from the words of Quran.com, the marks taken off
for g, (s, a) in enumerate(KEYS):
    i, j = AST[g], AST[g + 1] if g + 1 < len(AST) else len(IM)
    if any(x is None for x in IM[i:j]):
        q = [re.sub("[^\u0621-\u064a ]", "", x.replace("\u0671", "ا")) for x in QW[s - 1][a - 1]]
        if (s, a) == (27, 20) and len(q) != j - i: q = "وتفقد الطير فقال ما لي لا أرى الهدهد أم كان من الغائبين".split()
        assert len(q) == j - i, (s, a, q); IM[i:j] = q; print("spelling from Quran.com:", s, a, " ".join(q)[:60])
imla = []; g = 0
for s in range(1, 115):
    L = []
    for a in range(1, len(T[s - 1]) + 1):
        L.append(" ".join(x.replace(" ", "") for x in IM[AST[g]:AST[g + 1] if g + 1 < len(AST) else len(IM)])); g += 1      # one word of the mushaf stays one word: أولم
    imla.append(L)
json.dump({"t": imla, "fix": FIX}, open(OUT + "/imla.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))

# ---------- surahs ----------
LETTERS = "ابتثجحخدذرزسشصضطظعغفقكلمنهويءأإؤئةى"
HAR = ["fatha", "kasra", "damma", "sukun", "fathatan", "kasratan", "dammatan", "shadda"]
def letters(t): return [("ا" if c == "\u0671" else c) for c in t if "\u0621" <= c <= "\u064a" and c != "\u0640" or c == "\u0671"]
def marks(t):
    out = []; n = len(t)
    for i, c in enumerate(t):
        nx = t[i + 1] if i + 1 < n else ""
        if c == "\u064e": out.append(4 if nx == "\u06e2" else 0)
        elif c == "\u0650": out.append(5 if nx == "\u06ed" else 1)
        elif c == "\u064f": out.append(6 if nx == "\u06e2" else 2)
        elif c == "\u06e1": out.append(3)
        elif c in "\u064b\u08f0": out.append(4)
        elif c in "\u064d\u08f2": out.append(5)
        elif c in "\u064c\u08f1": out.append(6)
        elif c == "\u0651": out.append(7)
    return out
# The order of revelation as printed with the Madinah mushaf: the first 86 surahs are Makkan and the other 28 Madinan.
# (The source calls 13, 55 and 76 Makkan, against its own order of revelation.)
ORDER = {x["surah"]: (x["revelation_order"], 1 if x["revelation_order"] > 86 else 0) for x in J("surahs.json")["data"]}
OPENING = {   # how a surah opens: the ten kinds in al-Suyuti's al-Itqan (from Ibn Abi al-Isba')
    0: [1, 6, 18, 34, 35, 25, 67, 17, 57, 59, 61, 62, 64, 87],                                                   # praise
    1: [2, 3, 7, 10, 11, 12, 13, 14, 15, 19, 20, 26, 27, 28, 29, 30, 31, 32, 36, 38, 40, 41, 42, 43, 44, 45, 46, 50, 68],   # letters
    2: [4, 5, 22, 33, 49, 60, 65, 66, 73, 74],                                                                    # a call
    3: [8, 9, 16, 21, 23, 24, 39, 47, 48, 54, 55, 58, 69, 70, 71, 75, 90, 80, 97, 98, 101, 102, 108],              # a statement
    4: [37, 51, 52, 53, 77, 79, 85, 86, 89, 91, 92, 93, 95, 100, 103],                                            # an oath
    5: [56, 63, 81, 82, 84, 99, 110],                                                                             # a condition
    6: [72, 96, 109, 112, 113, 114],                                                                              # a command
    7: [76, 78, 88, 94, 105, 107],                                                                                # a question
    8: [83, 104, 111],                                                                                            # a prayer against
    9: [106]}                                                                                                     # a reason
OP = {s: k for k, v in OPENING.items() for s in v}; assert len(OP) == 114 and sum(map(len, OPENING.values())) == 114
def length(s):     # the long seven, the hundreds, the mathani, and the mufassal from Qaf on: long to 'Amma, middle to ad-Duha, short after it
    if s in (2, 3, 4, 5, 6, 7): return 0
    if s >= 93: return 5
    if s >= 78: return 4
    if s >= 50: return 3
    return -1 if s == 1 else 1 if len(T[s - 1]) >= 98 else 2      # the hundreds: a hundred ayahs or nearly
SAJDA = [(s, a) for s, a in KEYS if "\u06e9" in T[s - 1][a - 1]]
roots = collections.defaultdict(set)
for ln in open(os.path.join(SRC, "morph.txt"), encoding="utf8"):
    p = ln.rstrip("\n").split("\t")
    if len(p) > 3:
        m = re.search(r"ROOT:([^|]+)", p[3])
        if m: roots[m.group(1)].add(int(p[0].split(":")[0]))
rs = collections.defaultdict(list)
for r, S in roots.items():
    if len(S) == 1: rs[next(iter(S))].append(r)
strip = lambda x: re.sub("[\u06d6-\u06dc\u06de\u06e9]", "", x)
def key(x):          # the same word: the same letters and vowels, whatever the ending of its case and the signs of stopping, joining and recitation
    x = re.sub("[\u0640\u0652\u0653\u06d6-\u06ed\u08f0-\u08f2\u064b-\u064d]", "", x).replace("\u0671", "ا"); x = re.sub("^([\u0621-\u064a])\u0651", r"\1", x)
    return re.sub("[\u064e-\u0650]+$", "", re.sub("[\u064e-\u0650]+(ا?)$", r"\1", x)) or x
where = collections.defaultdict(set)
for s, a in KEYS:
    for x in words(s, a): where[key(x)].add(s)
SYS = ["madani-first", "madani-last", "makki", "basri", "dimashqi", "kufi"]; BP = J("book-boundary-primitives.json")["surahs"]
res = []
for s in range(1, 115):
    n = len(T[s - 1]); ay = [words(s, a) for a in range(1, n + 1)]; im = [imla[s - 1][a].split() for a in range(n)]
    d = {"n": n, "ord": ORDER[s][0], "md": ORDER[s][1], "len": length(s), "op": OP[s], "sj": [a for x, a in SAJDA if x == s]}
    # ayahs
    norm = [" ".join(x) for x in im]; c = collections.Counter(norm); d["au"] = len(c)
    d["ar"] = [[i + 1 for i, x in enumerate(norm) if x == k] for k, v in c.most_common() if v > 1]
    ln = [len(letters("".join(x))) for x in ay]; d["al"] = [ln.index(max(ln)) + 1, max(ln)]; d["as"] = [ln.index(min(ln)) + 1, min(ln)]
    # words
    fl = [(key(x), strip(x), a + 1) for a in range(n) for x in ay[a]]; wc = collections.Counter(y for y, _, _ in fl)
    d["w"] = len(fl); d["wu"] = len(wc); show = {}
    for y, x, _ in fl: show.setdefault(y, x)
    only = [y for y in wc if where[y] == {s}]; d["wo"] = [show[y] for y in only]
    d["wf"] = fl[0][1]; d["wl"] = fl[-1][1]; L = {y: len(letters(show[y])) for y in wc}; mx = max(L.values()); d["wg"] = [show[y] for y in wc if L[y] == mx][:6]
    mc = max(wc.values()); d["wm"] = [[show[y] for y in wc if wc[y] == mc][:8] if mc > 1 else [], mc]; d["ro"] = sorted(rs.get(s, []))
    # letters
    la = [letters("".join(x)) for x in ay]; lc = collections.Counter(c for x in la for c in x); d["l"] = sum(lc.values()); d["lc"] = [lc.get(c, 0) for c in LETTERS]
    d["dg"] = sum(x.count("\u0670") for a in ay for x in a)
    d["lf"] = la[0][0]; d["ll"] = la[-1][-1]; d["la"] = "".join(c for c in LETTERS if all(c in x for x in la)); d["ls"] = "".join(c for c in LETTERS if any(x[0] == c for x in la)); d["le"] = "".join(c for c in LETTERS if any(x[-1] == c for x in la))
    # vowels
    hm = [marks("".join(x)) for x in ay]; hc = collections.Counter(c for x in hm for c in x); d["hc"] = [hc.get(i, 0) for i in range(8)]; hh = [x for x in hm if x]
    fh = [c for x in hm for c in x if c != 7]; d["hf"] = fh[0]; d["hl"] = fh[-1]
    d["ha"] = [i for i in range(8) if all(i in x for x in hm)]; d["hs"] = [i for i in range(8) if any(next((c for c in x if c != 7), -1) == i for x in hh)]; d["he"] = [i for i in range(8) if any([c for c in x if c != 7][-1:] == [i] for x in hh)]
    # ayah counts of the schools: each place they differ on
    cnt = [n] * 6; dis = []
    for a, v in BP.get(str(s), {}).items():
        for p in v.get("internal", []):
            b = [x in p["counted_by"] for x in SYS]; dis.append([int(a), p["word"], sum(1 << i for i, x in enumerate(b) if x), 0])
            for i, x in enumerate(b): cnt[i] += x
        if "end" in v:
            b = [x in v["end"]["counted_by"] for x in SYS]; dis.append([int(a), v["end"]["word"], sum(1 << i for i, x in enumerate(b) if x), 1])
            for i, x in enumerate(b): cnt[i] -= not x
    d["c"] = cnt; d["cx"] = dis
    res.append(d)
CH = [c for p in (1, 2) for c in J(f"ch101_{p}.json")["data"] if c["title_ar"].startswith("سورة")]; assert len(CH) == 114, len(CH)
json.dump({"letters": LETTERS, "s": res, "dani": [c["id"] for c in CH]}, open(OUT + "/surah.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
print("words", sum(d["w"] for d in res), "letters", sum(d["l"] for d in res), "vowels", sum(sum(d["hc"]) for d in res))
print("counts", [sum(d["c"][i] for d in res) for i in range(6)], SYS)
for s in (112, 108, 67): print(s, json.dumps(res[s - 1], ensure_ascii=False)[:1700])
for f in ("imla.json", "surah.json"): print(f, os.path.getsize(f"{OUT}/{f}") // 1024, "KB")
