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
# ---- what each piece reads: [surah, [(letter of the text, second in the piece), ...], seconds of the piece, whether a video begins with it]
IX = Index("fath"); P = []; none = 0
for f in sorted(glob.glob(f"{HY}/fath_*.json")):
    x = json.load(open(f)); H = x["hyp"].translate(FOLD); hf = np.cumsum(x["hf"]) / 50; h = np.unique(grams(H, IX.k)) if len(H) >= IX.k else np.zeros(0, np.uint64)
    if len(h): i = np.minimum(np.searchsorted(IX.H, h), len(IX.H) - 1); c = np.bincount(IX.S[i[IX.H[i] == h]], minlength=115)
    else: c = np.zeros(115, int)
    hit = [int(s) for s in np.argsort(-c) if c[s] >= 6][:3]; got = False
    for s in hit:
        A = anchors(S[s].R, H)
        if len(A) < 6: continue
        # only what goes on at the pace of reading: single likenesses elsewhere are chance
        r = np.array([a[1] for a in A], float); t = np.array([hf[a[0]] for a in A]); pace = 12.; k = np.abs((r - np.median(r)) - (t - t[np.argsort(r)[len(r) // 2]]) * pace) < 25 * max(20, np.ptp(t)) ** .5 * 4 + 400
        r, t = r[k], t[k]
        if len(r) < 6: continue
        P.append({"s": s, "r": r, "t": t, "d": x["T"] / 50, "f": os.path.basename(f), "head": x["info"]["at"][0] < 3000, "u": x["info"]["u"]}); got = True
    none += not got
print(len(P), "pieces placed,", none, "not;", round(sum(p["d"] for p in P) / 3600, 1), "h")
json.dump([[p["f"], p["s"], int(p["r"][0]), int(p["r"][-1]), round(float(p["t"][0]), 1), round(float(p["t"][-1]), 1), p["d"], p["head"], len(p["r"])] for p in P], open(f"{HY}/../pieces.json", "w"))
# ---- the pieces in their videos
U, F, rep = [], collections.defaultdict(list), []
for (s, rg), (vid, D) in sorted(V.items(), key=lambda k: (k[0][0], k[0][1] or (0, 0))):
    T = S[s]; B = T.B; I = [i for i, b in enumerate(B) if not rg or rg[0] <= max(1, b["a"]) <= rg[1] and not (rg[0] == 20 and b["a"] == 20)]
    if not I: print("no text for", s, rg); continue
    a, z = int(T.st[T.w0[I[0]]]), int(T.st[T.w0[I[-1] + 1]]); Q = sorted((p for p in P if p["s"] == s and p["r"][0] >= a - 300 and p["r"][-1] <= z + 300), key=lambda p: p["r"][0])
    use = []
    for p in Q:                                      # two that read the same place: the one with more
        if use and p["r"][0] < use[-1]["r"][-1] - 60:
            if len(p["r"]) > len(use[-1]["r"]): use[-1] = p
            continue
        use.append(p)
    pc = [(p["r"][-1] - p["r"][0]) / max(1, p["t"][-1] - p["t"][0]) for p in use if p["r"][-1] - p["r"][0] > 1500]; pace = float(np.median(pc)) if pc else None
    F[s].append((vid, D, a, z, use, pace, I)); rep.append((s, rg, len(use), sum(p["d"] for p in use) / D))
paces = [x[5] for l in F.values() for x in l if x[5]]; P0 = float(np.median(paces)) if paces else 11.; print("letters in a second", round(P0, 2), "from", round(min(paces, default=0), 2), "to", round(max(paces, default=0), 2))
os.makedirs(f"{OUT}/fath", exist_ok=True); err = []
for s, L in F.items():
    T = S[s]; G, M = [], []; done = 0
    for vid, D, a, z, use, pace, I in L:
        pace = pace or P0; K = []                    # known: pieces as [letter at its beginning, letter at its end, seconds, anchors]
        for p in use:
            r0 = p["r"][0] - p["t"][0] * pace; r1 = p["r"][-1] + (p["d"] - p["t"][-1]) * pace; K.append([r0, r1, p["d"], p])
        head = K and K[0][3]["head"] and K[0][3]["r"][0] - a < 6000
        end = D - 4                                  # the video ends a moment after the last word
        first = K[0][3]["t"][0] - (K[0][3]["r"][0] - a) / pace if head else min(25, max(4, (D - (z - a) / pace) / 2)); x0 = a - first * pace if head else None
        # the gaps, in letters; their seconds share out what is left of the video's length
        pts = []; g = []; cur = a
        if head: K[0][0] = None
        for k in K: g.append(0 if k[0] is None else max(0, k[0] - cur)); cur = k[1]
        g.append(max(0, z - cur)); left = end - (0 if head else first) - sum(k[2] for k in K); tot = sum(g); q = left / tot * pace if tot > 0 else 1
        if tot > 3000 and not .6 < q < 1.6: rep.append(("pace of the gaps", s, vid, round(q, 2), round(left), round(tot / pace)))
        c = left / tot if tot > 0 and left > 0 else 1 / pace; t = 0 if head else first; pts.append((a, first if head else t))
        for k, y in zip(K, g):
            t += y * c; p = k[3]
            for r, u in zip(p["r"], p["t"]): pts.append((r, t + u))
            t += k[2]
        pts.append((z, max(end, pts[-1][1] + 1))); pts = np.array(sorted(pts)); r, t = pts[:, 0], np.maximum.accumulate(pts[:, 1])
        w0, w1 = T.w0[I[0]], T.w0[I[-1] + 1]; W = list(range(w0, w1, 25)) + [w1]; X = np.interp([T.st[w] for w in W], r, t); X = np.minimum(X, D); m = []; pw = pt = 0
        for i, (w, x) in enumerate(zip(W, X)):
            if 0 < i < len(W) - 1 and i % 2 and abs(x - (X[i - 1] + X[i + 1]) / 2) < .6: continue
            x = round(float(x) * 10); m += [w - pw, x - pt]; pw, pt = w, x
        G.append([len(U), 0, round(D * 100)]); U.append([vid, D]); M.append(m)
    json.dump({"g": G, "n": T.n, "q": [], "r": [], "m": M}, open(f"{OUT}/fath/{s}.json", "w"), separators=(",", ":"))
for s in range(1, 115):
    if s not in F: json.dump({"g": [], "n": S[s].n, "q": [], "r": [], "m": []}, open(f"{OUT}/fath/{s}.json", "w"), separators=(",", ":"))
json.dump({"u": U}, open(f"{OUT}/fath.json", "w"), separators=(",", ":"))
for r in rep: print(*r)
print(sum(os.path.getsize(f) for f in glob.glob(f"{OUT}/fath/*.json")) // 1024, "KB")
