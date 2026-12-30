"""Fath al-Qadir, read by Ahmad As-Sammak: only his videos on YouTube are whole. A copy of them on archive.org is broken into pieces that stand in the wrong files, about two thirds of the sound.
What is said in the pieces was listened to (tafsir_audio.py hear, dump); this finds which part of the book each piece reads, puts the pieces in their order into the video they are from, and fills the gaps between them by the pace of the reading:
so the app knows about where in a video a place of the text is read.
  python3 scripts/fath_map.py <folder with hyp/fath_*.json> <videos.json>  -> data/at/fath.json, data/at/fath/<surah>.json      (the text is taken from $TX)
  data/at/fath.json: {u: [[video, seconds], ...]}, data/at/fath/<surah>.json: {g: [[video, 0, end in 1/100 s], ...], n: [words of each block], q: [], r: [], m: for each video [words further on, tenths of a second further on, ...]}"""
import collections, glob, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from ta_book import *
HY, VID = sys.argv[1:3]; ROOT = os.path.join(os.path.dirname(__file__), ".."); OUT = f"{ROOT}/data/at"; NM = [x[0] for x in json.load(open(f"{ROOT}/quran.json"))["s"]]
nz = lambda t: re.sub(r"\s+", "", norm(t).translate(FOLD))
# ---- the videos: which surah, or which ayahs of Al-Baqarah
V = {}
for x in json.load(open(VID)):
    t = re.sub(r"[\u200e\u200f]", "", x["title"]); q = nz(t); f = re.search(r"من\s*الآ?ية\s*(\d+)\s*(?:إلى|الى|الي)\s*(\d+|آخر)", t); r = None
    if "الفاتحة" in t: s = 1
    elif "البقرة" in t: s = 2; r = (int(f[1]), 286 if f[2] == "آخر" else int(f[2])) if f else (1, 1)
    else:
        c = [i + 1 for i, n in enumerate(NM) if nz("سورة" + n) in q]; s = max(c, key=lambda i: len(nz(NM[i - 1]))) if c else {"الشرح": 94, "المسد": 111, "الإنسان": 76, "الانسان": 76, "الدهر": 76, "غافر": 40, "فصلت": 41, "التبت": 111}.get(next((k for k in ("الشرح", "المسد", "الإنسان", "الانسان", "الدهر") if k in t), ""), 0)
    if not s: print("which surah?", t); continue
    if (s, r) not in V: V[s, r] = (x["id"], x["duration"])
print(len(V), "videos; no video:", [s for s in range(1, 115) if not any(k[0] == s for k in V)])
# ---- the text of a surah as letters
class Sura:
    def __init__(self, s):
        self.B = blocks("fath", s); L, self.w0 = [], [0]
        for b in self.B: l = [x.translate(FOLD) for x in spoken(b)]; L += l; self.w0.append(self.w0[-1] + len(l))
        self.R = "".join(L); self.st = np.concatenate([[0], np.cumsum([len(x) for x in L])]); self.n = [b - a for a, b in zip(self.w0, self.w0[1:])]
S = {s: Sura(s) for s in range(1, 115)}
# ---- what each piece reads. A piece may still be two that touch by chance: it is cut where the text jumps
IX = Index("fath"); PACE = 7.3; P = []; none = []; lost = []
def best(H):
    h = np.unique(grams(H, IX.k)) if len(H) >= IX.k else np.zeros(0, np.uint64)
    if not len(h): return 0, 0
    i = np.minimum(np.searchsorted(IX.H, h), len(IX.H) - 1); c = np.bincount(IX.S[i[IX.H[i] == h]], minlength=115); return int(np.argmax(c)), int(c.max())
near = lambda r0, t0, r1, t1: abs((r1 - r0) - PACE * (t1 - t0)) <= 500 + 3 * (t1 - t0) and r1 > r0 - 40
def find(H, hf, a, b):
    """the stretches of the letters a..b that go on in one surah: [(surah, letters of the text, seconds, first and last letter heard)]"""
    if b - a < 150: return []
    s, n = best(H[a:b])
    if n < 8: return []
    A = anchors(S[s].R, H[a:b]); L = [[]]
    for h, r in A:
        if L[-1] and not near(L[-1][-1][1], hf[a + L[-1][-1][0]], r, hf[a + h]): L.append([])
        L[-1].append((h, r))
    m = max(L, key=len)
    if len(m) < 8: return []
    x, y = a + m[0][0], a + m[-1][0]; return find(H, hf, a, x) + [(s, np.array([q[1] for q in m], float), np.array([hf[a + q[0]] for q in m]), x, y)] + find(H, hf, y, b)
for f in sorted(glob.glob(f"{HY}/fath_*.json")):
    x = json.load(open(f)); H = x["hyp"].translate(FOLD); hf = np.cumsum(x["hf"]) / 50; T = x["T"] / 50; L = []; b = os.path.basename(f)
    for g in find(H, hf, 0, len(H)):
        if L and L[-1][0] == g[0] and near(L[-1][1][-1], L[-1][2][-1], g[1][0], g[2][0]): q = L[-1]; L[-1] = (q[0], np.concatenate([q[1], g[1]]), np.concatenate([q[2], g[2]]), q[3], g[4])
        else: L.append(g)
    L = [g for g in L if np.ptp(g[2]) > 12 and 4 < np.ptp(g[1]) / np.ptp(g[2]) < 11]
    if not L: none.append((b, round(T))); continue
    cut = [0.] + [(p[2][-1] + q[2][0]) / 2 for p, q in zip(L, L[1:])] + [T]
    for n, (g, u, v) in enumerate(zip(L, cut, cut[1:])): P.append({"s": g[0], "r": g[1], "t": g[2] - u, "d": v - u, "f": f"{b}#{n}" if len(L) > 1 else b, "head": n == 0 and x["info"]["at"][0] < 3000})
print(len(P), "pieces placed;", round(sum(p["d"] for p in P) / 3600, 1), "h; not:", len(none), round(sum(x[1] for x in none) / 3600, 1), "h", none[:40])
json.dump([[p["f"], p["s"], int(p["r"][0]), int(p["r"][-1]), round(float(p["t"][0]), 1), round(float(p["t"][-1]), 1), round(p["d"], 1), p["head"], len(p["r"])] for p in P], open(f"{HY}/../pieces.json", "w"))
# ---- the pieces in their videos
U, F, rep = [], collections.defaultdict(list), []
for (s, rg), (vid, D) in sorted(V.items(), key=lambda k: (k[0][0], k[0][1] or (0, 0))):
    T = S[s]; B = T.B; I = [i for i, b in enumerate(B) if not rg or rg[0] <= max(1, b["a"]) <= rg[1] and not (rg[0] == 20 and b["a"] == 20)]
    if not I: print("no text for", s, rg); continue
    a, z = int(T.st[T.w0[I[0]]]), int(T.st[T.w0[I[-1] + 1]]); Q = sorted((p for p in P if p["s"] == s and p["r"][0] >= a - 300 and p["r"][-1] <= z + 300), key=lambda p: p["r"][0])
    use = []
    for p in Q:                                      # two that read the same place: the one with more
        if use and p["r"][0] < use[-1]["r"][-1] - 60:
            k = use[-1] if len(p["r"]) > len(use[-1]["r"]) else p; lost.append((s, k["f"], round(k["d"])))
            if k is not p: use[-1] = p
            continue
        use.append(p)
    pc = [(p["r"][-1] - p["r"][0]) / max(1, p["t"][-1] - p["t"][0]) for p in use if p["r"][-1] - p["r"][0] > 1500]; pace = float(np.median(pc)) if pc else None
    F[s].append((vid, D, a, z, use, pace, I)); rep.append((s, rg, len(use), sum(p["d"] for p in use) / D))
paces = [x[5] for l in F.values() for x in l if x[5]]; P0 = float(np.median(paces)) if paces else 11.; print("letters in a second", round(P0, 2), "from", round(min(paces, default=0), 2), "to", round(max(paces, default=0), 2))
def lay(a, z, D, use, pace, say=None, late=False):
    """the letters a..z of the text are read in a video of D seconds, and these pieces of it are known: [letters], [seconds]"""
    K = []                                           # letter at its beginning, letter at its end, seconds, the piece
    for p in use: K.append([p["r"][0] - p["t"][0] * pace, p["r"][-1] + (p["d"] - p["t"][-1]) * pace, p["d"], p])
    head = bool(K) and K[0][3]["head"] and K[0][3]["r"][0] - a < 6000; end = D - 4      # the video ends a moment after the last word
    first = K[0][3]["t"][0] - (K[0][3]["r"][0] - a) / pace if head else min(25, max(4, (D - (z - a) / pace) / 2))
    # the gaps, in letters; their seconds share out what is left of the video's length
    g = []; cur = a
    for n, k in enumerate(K): g.append(0 if head and not n else max(0, k[0] - cur)); cur = k[1]
    g.append(max(0, z - cur)); left = end - (0 if head else first) - sum(k[2] for k in K); tot = sum(g); q = left / tot * pace if tot > 0 else 1
    if say is not None and tot > 3000 and not .75 < q < 1.33: say.append(("pace of the gaps", round(q, 2), round(left), round(tot / pace)))
    if late and not head and left - tot / pace > 0: first += left - tot / pace; left = tot / pace      # the beginning of what is read is not in the text: it takes the time that is over
    c = left / tot if tot > 0 and left > 0 else 1 / pace; t = 0 if head else first; pts = [(a, max(0, first))]
    for k, y in zip(K, g):
        t += y * c
        pts += [(r, t + u) for r, u in zip(k[3]["r"], k[3]["t"])]; t += k[2]
    pts.append((z, max(end, pts[-1][1] + 1))); pts = np.array(sorted(pts)); return pts[:, 0], np.maximum.accumulate(pts[:, 1])
if os.environ.get("TEST"):                           # how far off is the middle of a piece when it is not known?
    e = []
    for s, L in F.items():
        for vid, D, a, z, use, pace, I in L:
            if not pace: continue
            r, t = lay(a, z, D, use, pace)
            for n, p in enumerate(use):
                if p["d"] < 150 or p["head"]: continue
                m = (p["r"][0] + p["r"][-1]) / 2; r1, t1 = lay(a, z, D, use[:n] + use[n + 1:], pace); e.append((abs(float(np.interp(m, r, t) - np.interp(m, r1, t1))), s, vid, round(p["d"]), round(D)))
    x = np.array([q[0] for q in e]); print("left out one by one:", len(x), "median", round(float(np.median(x)), 1), "90 %", round(float(np.quantile(x, .9)), 1), "most", sorted(e)[-6:])
os.makedirs(f"{OUT}/fath", exist_ok=True)
for s, L in F.items():
    T = S[s]; G, M = [], []
    for vid, D, a, z, use, pace, I in L:
        w = []; r, t = lay(a, z, D, use, pace or P0, w, T.n[0] == 0 and not M); rep += [(s, vid, *x) for x in w]
        w0, w1 = T.w0[I[0]], T.w0[I[-1] + 1]; W = list(range(w0, w1, 25)) + [w1]; X = np.interp([T.st[w] for w in W], r, t); X = np.minimum(X, D); m = []; pw = pt = 0
        for i, (w, x) in enumerate(zip(W, X)):
            if 0 < i < len(W) - 1 and i % 2 and abs(x - (X[i - 1] + X[i + 1]) / 2) < .6: continue
            x = round(float(x) * 10); m += [w - pw, x - pt]; pw, pt = w, x
        G.append([len(U), 0, round(D * 100)]); U.append([vid, D]); M.append(m)
    json.dump({"g": G, "n": T.n, "q": [], "r": [], "m": M}, open(f"{OUT}/fath/{s}.json", "w"), separators=(",", ":"))
for s in range(1, 115):
    if s not in F: json.dump({"g": [], "n": S[s].n, "q": [], "r": [], "m": []}, open(f"{OUT}/fath/{s}.json", "w"), separators=(",", ":"))
json.dump({"u": U}, open(f"{OUT}/fath.json", "w"), separators=(",", ":"))
print("read twice, left out:", len(lost), round(sum(x[2] for x in lost) / 3600, 1), "h", lost[:30])
for r in rep: print(*r)
print(sum(os.path.getsize(f) for f in glob.glob(f"{OUT}/fath/*.json")) // 1024, "KB")
