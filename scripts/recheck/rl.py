"""Everything that is worked out from what was heard (lab/<rec>/<k>.npz)."""
import json, os, sys, ctypes, collections, numpy as np
R0 = "/home/claude/maqraati/"; V = json.load(open("/tmp/fc/m/vocab.json")); ID = {c: i for i, c in enumerate(V)}
WORDS = json.load(open("/tmp/rl/words.json")); BAS = json.load(open("/tmp/rl/bas.json"))
QPC = json.load(open(R0 + "data/qpc_words.json"))                 # the words as the data and the mushaf page count them
for _s in range(114):
    for _a in range(len(QPC[_s])):
        if len(QPC[_s][_a]) != len(WORDS[_s][_a]): WORDS[_s][_a] = [[ID[c] for c in w if c in ID] if w[0] != "#" else [] for w in QPC[_s][_a]]
# letters -> kinds of sound for the comparison: vowel signs and marks are left out
RED = np.zeros(64, np.uint8)                                      # 0: left out
def _set(chars, v):
    for c in chars: RED[ID[c]] = v
RED[63] = 0
for i, g in enumerate(["ءأؤإئٔ", "اٰٱ", "ىيۦۧ", "وۥ", "هة", "ت", "ط", "د", "ض", "ذ", "ظ", "ز", "س", "ص", "ث", "ك", "ق", "ح", "خ", "ع", "غ", "ف", "ب", "م", "ن", "ل", "ر", "ج", "ش"], 1): _set(g, i)
RED = np.append(RED[:63], 63).astype(np.uint8)                     # 63: letters read by their names
KIND = {k: i for i, k in enumerate(["ء", "ا", "ي", "و", "ه", "ت", "ط", "د", "ض", "ذ", "ظ", "ز", "س", "ص", "ث", "ك", "ق", "ح", "خ", "ع", "غ", "ف", "ب", "م", "ن", "ل", "ر", "ج", "ش"], 1)}
SUB = np.full((64, 64), 4, np.uint8); np.fill_diagonal(SUB, 0)
for g in ["ءا", "اي", "او", "ءي", "ءو", "هت", "تط", "دض", "ذظز", "سصث", "كق", "حه", "خغ", "عء", "دط", "مبن", "نل", "ضظ"]:
    for a in g:
        for b in g:
            if a != b: SUB[KIND[a], KIND[b]] = min(SUB[KIND[a], KIND[b]], 2)
DEL, INS = 3, 3
LIB = ctypes.CDLL("/tmp/rl/relab.so"); P = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
def reduce_word(w):
    r = [RED[k] for k in w]; return [int(v) for v in r if v]
def anchors(R, H, n=9):
    """places where the same row of n letters stands once in the text and once in what was heard, in order"""
    def grams(X):
        d = collections.defaultdict(list); b = bytes(X.tolist())
        for i in range(len(b) - n + 1): d[b[i:i + n]].append(i)
        return d
    a, b = grams(R), grams(H); pts = sorted((v[0], a[k][0]) for k, v in b.items() if len(v) == 1 and k in a and len(a[k]) == 1)
    # longest rising chain
    import bisect
    tail, idx, prev = [], [], [-1] * len(pts)
    for i, (h, r) in enumerate(pts):
        j = bisect.bisect_left(tail, r)
        if j == len(tail): tail.append(r); idx.append(i)
        else: tail[j] = r; idx[j] = i
        prev[i] = idx[j - 1] if j else -1
    c = []; i = idx[-1] if idx else -1
    while i >= 0: c.append(pts[i]); i = prev[i]
    return c[::-1], pts
def walk(R, ws, H, cutm=None, ab=None, back0=7, back1=20, backw=4, sk0=9, sk1=30, x0=9, x1=2, B0=700, bmax=9000, verbose=False):
    """cutm[m]: is there a pause before letter m (there the reader may go back; elsewhere it is unlikely)"""
    L, M = len(R), len(H); ch, pts = anchors(R, H)
    x = [0] + [c[0] for c in ch] + [M]; y = [0] + [c[1] for c in ch] + [L]
    mid = np.round(np.interp(np.arange(M + 1), x, y)).astype(np.int32)
    gap = max([abs((y[i + 1] - y[i]) - (x[i + 1] - x[i])) for i in range(len(x) - 1)] + [0]); B = int(min(bmax, max(B0, gap + 500)))
    at = np.zeros(M, np.int32); jm = np.zeros(3 * 20000, np.int32); cost = ctypes.c_int(0); R = np.ascontiguousarray(R, np.uint8); H = np.ascontiguousarray(H, np.uint8); ws = np.ascontiguousarray(ws, np.int32); S = np.ascontiguousarray(SUB)
    ab = np.zeros(len(ws), np.uint8) if ab is None else np.ascontiguousarray(ab, np.uint8); cutm = np.full(M + 1, 2, np.uint8) if cutm is None else np.ascontiguousarray(cutm, np.uint8); i32, u8 = ctypes.c_int, ctypes.c_uint8
    k = LIB.walk(P(R, u8), L, P(ws, i32), len(ws) - 1, P(H, u8), M, P(mid, i32), B, P(S, u8), DEL, INS, P(cutm, u8), back0, back1, backw, sk0, sk1, P(ab, u8), x0, x1, P(at, i32), P(jm, i32), 20000, ctypes.byref(cost))
    if verbose: print("letters", L, "heard", M, "anchors", len(ch), "band", B, "cost", cost.value, "jumps", k)
    return at, jm[:3 * max(k, 0)].reshape(-1, 3)[::-1], cost.value, k

NAY = [len(x) for x in WORDS]
NLET = json.load(open(R0 + "quran.json"))["t"]
MUQ = {(2, 1), (3, 1), (7, 1), (10, 1), (11, 1), (12, 1), (13, 1), (14, 1), (15, 1), (19, 1), (20, 1), (26, 1), (27, 1), (28, 1), (29, 1), (30, 1), (31, 1), (32, 1), (36, 1), (38, 1), (40, 1), (41, 1), (42, 1), (42, 2), (43, 1), (44, 1), (45, 1), (46, 1), (50, 1), (68, 1)}
CDN = "https://cdn.mp3quran.net/audio/"
SRC = {"husary": "mahmoud-husary/r1", "husary_mjw": "mahmoud-husary/r2", "husary_mlm": "mahmoud-husary/r6", "minshawi": "muhammad-minshawi/r1", "minshawi_mjw": "muhammad-minshawi/r2", "basit": "https://download.quranicaudio.com/quran/abdul_basit_murattal", "basit_mjw": "abdulbasit-abdulsamad/r1",
       "banna": "mahmoud-banna/r1", "banna_mjw": "mahmoud-banna/r2", "naina": "ahmad-naina/r1", "tunaiji": "khalifa-tunaiji/r1", "afasy": "mishary-alafasy/r1", "sudais": "abdulrahman-sudais/r1", "shuraim": "saud-shuraim/r1", "maher": "maher-muaiqly/r1",
       "ghamdi": "saad-ghamdi/r1", "dosari": "yasser-dosari/r1", "shatri": "abubakr-shatri/r1", "hudhaifi": "ali-hudhaifi/r1", "ayyub_mrt": "muhammad-ayyub/r1"}
_CACHE = {}
def data(rec):
    """the present data of a recording (only to be read: it is kept)"""
    if rec not in _CACHE: _CACHE[rec] = data_(rec)
    return _CACHE[rec]
def data_(rec):
    if rec in SRC:      # a recording that is new here
        D = {}
        for s in range(1, 115): f = f"/tmp/rl/lab2/{rec}/{s - 1}.npz"; m = json.loads(str(np.load(f)["meta"])) if os.path.exists(f) else {}; n = NAY[s - 1]; D[str(s)] = dict(u=f"{'' if '://' in SRC[rec] else CDN}{SRC[rec]}/{s:03d}.mp3", segs=[None] * n, w=[None] * n, b=[None] * n, dur=round(m.get("dur", 0), 2), frames=m.get("nf", 0), sz=m.get("sz", 0))
        return D
    b = f"/tmp/rl/base/{rec}.json"; return json.load(open(b if os.path.exists(b) else R0 + f"data/{rec}.json"))      # base: the data as it was before the new cuts
def files(D):
    F = {}
    if not any(g for e in D.values() if "segs" in e for g in e["segs"]): return [(D[str(s)]["u"], D[str(s)]["dur"], [(s, a) for a in range(1, NAY[s - 1] + 1)]) for s in range(1, 115)]
    for s in sorted((k for k in D if k.isdigit()), key=int):
        e = D[s]
        for i, g in enumerate(e["segs"]):
            if g: x = e["fs"][e["f"][i]] if "fs" in e else e; F.setdefault(x["u"], [x.get("dur") or 0, []])[1].append((int(s), i + 1))
    return [(u, d, a) for u, (d, a) in F.items()]
def text_of(ay, whole=True):
    """the words of a file: [(surah, ayah, word)], ayah 0 = the basmala before the first ayah; whole: also ayahs that the data does not have"""
    out = []; S = []
    for s, a in ay:
        if s not in S: S.append(s)
    for s in S:
        A = [a for q, a in ay if q == s]; lo, hi = min(A), max(A)
        if whole and len(S) > 0:
            if s != S[0] or lo <= 3: lo = 1
            if s != S[-1] or NAY[s - 1] - hi <= 3: hi = NAY[s - 1]
        rng = range(lo, hi + 1) if whole else A
        for a in rng:
            if a == 1 and s not in (1, 9): out += [(s, 0, i) for i in range(4)]
            out += [(s, a, i) for i in range(len(WORDS[s - 1][a - 1]))]
    return out
def letters(q):
    s, a, i = q; w = BAS[i] if a == 0 else WORDS[s - 1][a - 1][i]
    if i == 0 and (s, a) in MUQ: return [63] * 6                 # letters that are read by their names are not written by the listener: a sign of their own stands for them, in the text and in what was heard
    return reduce_word(w)
class Path:
    """the way through the text of one transcription. t: moments of its letters (s), k: the letters, cut: moments of the pauses (s)"""
    def __init__(self, W, t, k, cut, slack=1.0, lett=letters, weak=()):
        self.W = W; r = [lett(q) for q in W]; self.ws = np.cumsum([0] + [len(x) for x in r]); self.R = np.array([c for x in r for c in x], np.uint8)
        red = RED[k]; self.li = np.nonzero(red)[0]; self.H = red[self.li]; self.t = np.asarray(t, float)[self.li]; self.src = None
        M = len(self.H); cm = np.zeros(M + 1, np.uint8); cm[0] = cm[M] = 2      # 2: a pause, 1: perhaps
        if M:
            cm[1:M][np.diff(self.t) >= .5] = 1; cm[1:M][np.diff(self.t) >= slack] = 2; i = np.concatenate([np.searchsorted(self.t, np.asarray(cut, float) + d) for d in (-.03, .08)]); cm[i[(i > 0) & (i < M)]] = 2
            if len(weak): i = np.searchsorted(self.t, np.asarray(weak, float) - .03); i = i[(i > 0) & (i < M)]; cm[i] = np.maximum(cm[i], 1)
        ab = np.array([i == 0 or W[i][:2] != W[i - 1][:2] for i in range(len(W))] + [True], np.uint8); self.cm = cm; self.at, self.jm, self.cost, self.ok = walk(self.R, self.ws, self.H, cm, ab)
        self.wi = np.where(self.at >= 0, np.searchsorted(self.ws, np.maximum(self.at, 0), "right") - 1, -1)
        self.good = np.array([a >= 0 and self.H[i] == self.R[a] for i, a in enumerate(self.at)], bool)
    def passes(self):
        """what was read, in the order of reading: passes (a new one begins where he goes back or leaves out something) of
        [word, moment of its first letter, place of that letter in the word, moment of its last letter, letters right, letters it has, place of the last letter]"""
        cut = sorted({int(m) for m, a, b in self.jm}); out = []; cur = []; j = 0; last = None
        for h in range(len(self.H)):
            while j < len(cut) and cut[j] <= h:
                if cur: out.append(cur); cur = []
                j += 1; last = None
            w = int(self.wi[h])
            if w < 0: continue
            t = float(self.t[h]); off = int(self.at[h] - self.ws[w]); g = int(self.good[h])
            if last is not None and last[0] == w: last[3] = t; last[4] += g; last[6] = off
            else: last = [w, t, off, t, g, int(self.ws[w + 1] - self.ws[w]), off]; cur.append(last)
        if cur: out.append(cur)
        return out
def ldist(x, y):
    """letters by which y differs from the part of x that is most like it"""
    p = [0] * (len(x) + 1)
    for i, c in enumerate(y, 1):
        q = [i]
        for j, d in enumerate(x, 1): q.append(min(p[j - 1] + (SUB[c][d] > 0) * (1 if SUB[c][d] > 2 else .5), p[j] + 1, q[-1] + 1))
        p = q
    return min(p)
def voice_end(dv, t, te, need=18):
    """before a long silence the listener writes the last letters late, somewhere in the silence or only when the voice begins again: the moment when the voice really ended. t: the first letter of the word, te: its last"""
    n = len(dv); i = min(n - 1, int(te * 50)); a, b = max(0, i - 250), min(n, i + 250)
    if te <= t or b - a < 20: return te
    hi, lo, h9 = np.percentile(dv[a:b], [75, 5, 93]); hi = max(hi, h9 - 8); lo = max(hi - 50, min(lo, np.percentile(dv[max(0, i - 1500):i + 1500:5], 4))); th = lo + .35 * (hi - lo)      # the quiet of this recording: a soft voice between louder ones is none
    if hi - lo < 12: return te
    j = i; stop = int(t * 50) + 2; k = i + 2 if i + 2 < n else i; q = 0
    while k > stop and k > i - 60:                             # has the voice begun again after a silence? The last one before that moment, no further back than a second
        q = q + 1 if dv[k] < th else 0
        if q >= need: break
        k -= 1
    if q >= need: j = k
    elif dv[max(0, i - 2):i + 3].max() >= th: return te
    while j > stop and dv[j] < th: j -= 1
    return min(te, j / 50 + .04) if i - j > 5 else te
NAMES = {("minshawi_mjw", 40): [(1, 17.3, 19.2)]}      # looked up by hand: the end of another surah and an audience before them
class Heard:
    """a file of a recording as it was heard: in long stretches (a), phrase by phrase (b), and the best of both"""
    def __init__(self, rec, k, ay, lab="/tmp/rl/lab2"):
        z = np.load(f"{lab}/{rec}/{k}.npz"); self.meta = json.loads(str(z["meta"])); self.rec, self.n, self.ay, self.lab = rec, k, ay, lab; self.W = text_of(ay)
        self.db, self.vo, self.dl = z["db"].astype(np.int16), z["vo"], z["dl"].astype(np.int64); self.dv = np.maximum(z["dv"].astype(np.int16), self.db - 4)      # an s is loud above the band of the voice: it is no silence
        p_ = np.pad(self.dv, 2, mode='edge'); self.ds = np.median(np.lib.stride_tricks.sliding_window_view(p_, 5), axis=1).astype(np.int16)      # without clicks: to tell where it is silent
        if "cut" in z: self.cut = z["cut"] * .02; self.strength(); self.raw = {n: (z[n + "t"] * .02, z[n + "k"], z[n + "p"]) for n in "ab"}
        else: import phr; self.cut = np.array(phr.splits(self.dv, deep=12, hold=8)[0]) * .02; self.strength(); f = .02 if "slow" in self.meta else .04; self.raw = {n: (z["t"] * f, z["k"], z["p"]) for n in "ab"}
        # where letters are read by their names (alif lam ra) the listener guesses words: what it wrote there gives way to a sign of its own
        D = data(rec); self.names = []; unknown = []
        for s, a in ay:
            e = D[str(s)]; g, w = e["segs"][a - 1], e["w"][a - 1]
            if (s, a) in MUQ:
                if g and w: self.names.append((s, a, w[0] + .1, (w[1] if len(w) > 1 else g[1]) - .04))
                else: unknown.append((s, a))
        if unknown: self.find_names(unknown)
        for n, (t, kk, p) in list(self.raw.items()):
            m = np.ones(len(t), bool); T, K, Q = [], [], []
            for s, a, x, y in self.names: m &= ~((t >= x - .1) & (t <= y + .12)); T.append(np.linspace(x + .02, max(x + .3, y - .02), 6)); K.append(np.full(6, 63, np.uint8)); Q.append(np.full(6, 255, np.uint8))
            t, kk, p = np.concatenate([t[m]] + T), np.concatenate([kk[m]] + K), np.concatenate([p[m]] + Q); o = np.argsort(t, kind="stable"); self.raw[n] = (t[o], kk[o], p[o])
        self.A, self.B = (Path(self.W, *self.raw[n][:2], self.cut[self.strong], weak=self.cut[~self.strong]) for n in "ab"); self.mix()
    def strength(self):
        """is a cut between two phrases a real pause? In a dry studio recording the sound falls a little inside words too"""
        from st import RULES; from border import quiet
        need = .85 * RULES[self.rec].get("mid", 12.0); self.strong = np.array([i in (0, len(self.cut) - 1) or quiet(self.dv, int(c * 50) - 12, int(c * 50) + 12)[1][0] >= need for i, c in enumerate(self.cut)], bool)
    def find_names(self, unknown):
        """where they are read, when nothing is known yet: between the end of the basmala and the first words that are surely heard"""
        from make import dips; from build import Sound; from st import RULES
        snd = Sound(self); RU = RULES[self.rec]; need = max(8.5, .3 * RU.get("typ", 16.0)); red63 = lambda q: [] if q[2] == 0 and q[:2] in MUQ else letters(q); self.odd = []
        Xs = [Path(self.W, *self.raw[n][:2], self.cut, lett=red63) for n in "ba"]; g = np.diff(self.raw["b"][0]); g = g[(g > 0) & (g < 1.5)]; pc = float(np.clip(g.mean() / .125, .7, 3)) if len(g) > 50 else 1.0
        for s in sorted({q[0] for q in unknown}):
            if (self.rec, s) in NAMES: self.names += [(s, a_, x0, x1) for a_, x0, x1 in NAMES[(self.rec, s)]]; continue
            A = sorted(a for q, a in unknown if q == s); tbs, t1s, W1s, sure, from_ = [], [], [], [], []
            for X in Xs:
                O = [w for p in X.passes() for w in p]; tb = None; run = []; t1 = None
                for w in O:                                    # the basmala: its first complete reading; its last letter can be taken from what follows (ha mim)
                    q = self.W[w[0]]
                    if q[0] == s and q[1] == 0 and q[2] == 3 and w[4] >= 3: c = [v for v in self.cut if w[1] + .3 < v < w[1] + 3.5]; tb = voice_end(self.ds, w[1], min([w[3], w[1] + 2.0] + [v - .1 for v in c[:1]])); break
                    if q[0] == s and q[1] >= 1 and w[4] >= 3: break
                for w in O:                                    # three words in a row of what follows
                    q = self.W[w[0]]
                    if q[0] == s and q[1] >= A[0] and w[1] > (tb or 0) + .3 and w[4] >= .65 * w[5] and w[5] > 0:
                        run = run + [w] if run and w[0] == run[-1][0] + 1 and w[1] - run[-1][3] < 2.0 * pc else [w]
                        if len(run) == 3 or len(run) == 2 and s != 3 and sum(v[4] for v in run) >= 7: t1 = run[0][1]; W1s.append((t1, run[0][0])); break
                    else: run = []
                if tb is not None: tbs.append(tb)
                for i, w in enumerate(O):                      # all of it, one word after the other: then its end is sure
                    if self.W[w[0]] == (s, 0, 3) and w[4] >= 3 and (t1 is None or w[1] < t1):
                        r_ = {v[0]: v for v in O[max(0, i - 3):i] if self.W[v[0]][:2] == (s, 0) and w[1] - v[1] < 12 * pc}; g_ = [r_[w[0] - 3 + n_][4] if w[0] - 3 + n_ in r_ else 0 for n_ in range(3)] + [w[4]]
                        if g_[0] >= 3 and g_[1] >= 3 and g_[2] >= 5 and g_[3] >= 4: from_.append(r_[w[0] - 3][1]); c = [v for v in self.cut if w[1] + .3 < v < w[1] + 3.5]; sure.append(voice_end(self.ds, w[1], min([w[3], w[1] + 2.0] + [v - .1 for v in c[:1]])))
                if t1 is not None: t1s.append(t1)
            if not t1s: self.odd.append((s, "what follows was not heard")); continue
            t1 = min(t1s); e_ = snd.e[:max(50, int(t1 * 50))]; z_ = e_[e_ > 20] if (e_ > 20).mean() > .5 else e_; top = float(np.percentile(z_, 90)); fl = float(np.percentile(np.concatenate([z_, snd.e[len(e_):len(e_) + 200]]), 3))
            # stops: where the sound falls most of the way to the quiet of this room, for a quarter of a second at least (soft syllables do not go that far)
            q_ = e_ < max(fl + .45 * (top - fl), top - 30); deep_ = max(fl + .28 * (top - fl), top - 38); D_ = []; i = 0      # the file may begin with a silence that is much deeper than the stops in the room
            while i < len(q_):
                if not q_[i]: i += 1; continue
                j = i
                while j + 1 < len(q_) and (q_[j + 1] or j + 3 < len(q_) and q_[j + 2:j + 4].all()): j += 1
                if D_ and i * .02 - D_[-1][2] < .3: g_ = D_.pop(); i = int(round(g_[0] * 50))      # a click in a silence
                if j - i >= 13 and e_[i:j + 1].min() < deep_: D_.append((i * .02, (i + j) * .01, (j + 1) * .02, top - float(e_[i:j + 1].min())))
                i = j + 1
            v0 = D_[0][2] if D_ and D_[0][0] < .3 else 0.0; D_ = [x for x in D_ if x[0] > v0 + .8 and x[2] < t1 - .05]
            # the stretches of voice before those words; which of them is the basmala?
            B_ = list(zip([v0] + [x[2] for x in D_], [x[0] for x in D_] + [t1])); bas = [c for i in range(4) for c in reduce_word(BAS[i])]; sims = []
            for x0, x1 in B_:
                m = 0.0
                for n in "ba":
                    t, k = self.raw[n][:2]; hs = [int(v) for v in RED[k[(t > x0 - .1) & (t < x1 + 1.0)]] if v and v < 63]; m = max(m, 1 - ldist(hs[-len(bas) - 14:], bas) / len(bas) if hs else 0.0)
                sims.append(m)
            ib = int(np.argmax(sims)) if max(sims) >= .6 else 0 if len(B_) > 1 and sims[0] >= .2 and B_[0][1] - B_[0][0] > 2.5 and t1 - B_[1][0] > .9 else None; tb = min(tbs) if tbs else 0.0      # one that was hardly made out is the first stretch
            tbs = [v for v in tbs if ib is not None and B_[ib][0] < v < B_[ib][1] + .6]; tb = min(tbs) if tbs else 0.0
            # it is read in the first stretch, or after the seeking of refuge (which has dh and sh); he writes the letters like a basmala, too
            ref_ = any({KIND["ذ"], KIND["ش"], KIND["ط"]} <= {int(RED[k_]) for t_, k_ in zip(*self.raw[n][:2]) if t_ < B_[0][1]} for n in "ab"); sure = [v for v, x in zip(sure, from_) if (x < B_[0][1] or ref_ and len(B_) > 1 and x < B_[1][1]) and not any(x < d_[1] < v and d_[2] - d_[0] > 1.5 for d_ in D_)]
            tb0 = min(sure) if sure else 0.0; ib_ = next((i for i, (x0, x1) in enumerate(B_) if sure and x0 < tb0 < x1 + .6), None)      # the stretch in which it surely ends (the first time: he writes the letters like a basmala, too)
            if ib_ is not None and ib is not None and max(sims) >= .6 and not (ib_ == ib and B_[ib][1] > tb0 + max(3.0, 2.5 * pc)): ib_ = None      # the stretches are clear
            if ib_ is not None:
                tb = tb0; dd = [x for x in D_ if x[0] >= tb - .5]; more = lambda x: max(sum(1 for t_, k_ in zip(*self.raw[n][:2]) if tb + .15 < t_ < x - .05 and RED[k_]) for n in 'ab'); st = next((x for x in dd if x[0] - tb < 1.0 or x[0] - tb < 1.8 and x[3] >= 28 or x[0] - tb < 3.0 and not more(x[0])), None); on = st[2] if st else None; ib = ib_; tbs = [tb]
                if on is None:                                 # a stop with an echo does not go down that far
                    i = int((tb + .1) * 50); n_ = 0
                    while i < min(len(e_), int((tb + 3.6) * 50)):
                        n_ = n_ + 1 if e_[i] < top - 17 else 0
                        if n_ == 14:
                            if not more((i - 13) * .02):
                                while i < len(e_) - 1 and e_[i] < top - 17: i += 1
                                on = i * .02
                            break
                        i += 1
                if on is None: on = tb + .15
            elif ib is not None and ib + 1 < len(B_) and t1 - B_[ib + 1][0] > .9: on = B_[ib + 1][0]; dd = [x for x in D_ if x[1] > on]; tbs = tbs or [B_[ib][1]]      # they come after the stop
            else:
                dd = [x for x in D_ if x[0] >= tb - .5]
                if tbs: st = next((x for i, x in enumerate(dd) if x[0] - tb < 1.4 or x[0] - tb < 4.0 * pc and (t1 - x[2] > 1.2 or i + 1 < len(dd) and dd[i + 1][0] - x[2] > .5)), None); on = st[2] if st else tb + .15
                else: on = v0 if not dd else dd[-1][2] if t1 - dd[-1][2] > 1.2 * pc else dd[-2][2] if len(dd) > 1 else v0      # also where the recording has no basmala
            i = k_ = int(on * 50) - 1                          # the first syllable (alif) can stand apart
            while k_ > i - 22 and k_ > 4 and e_[k_] < top - 12: k_ -= 1
            z = k_
            while z > 0 and k_ - z < 22 and e_[z - 1] >= top - 14: z -= 1
            if i - 22 < k_ < i and 3 <= k_ - z <= 20 and e_[max(0, z - 12):z + 1].min() < top - 17 and z * .02 > max([tb0 + .1] + [v + .1 for v in tbs]): on = z * .02
            if os.environ.get('DBGN'): print('DBGN', self.rec, s, 'blocks', [(round(x, 2), round(y, 2)) for x, y in B_], 'sims', [round(float(v), 2) for v in sims], 'sure', [round(float(v), 2) for v in sure], 'tbs', [round(float(v), 2) for v in tbs], 't1', round(t1, 2), 'ib', ib, ib_, 'on', round(on, 2), 'top fl', round(top), round(fl), 'W1s', [(round(x, 2), self.W[w]) for x, w in W1s])
            rest = [x for x in dd if x[1] > on + .4]; last = [x for x in rest if x[2] >= t1 - .8]; end = last[-1][0] if last else t1 - .3
            nxt = next(i for i, q in enumerate(self.W) if q == (s, A[-1], 0)) + 1
            if min(W1s)[1] > nxt and rest and rest[0][0] - on > 1.2 and len(A) == 1: last = rest[:1]; end = rest[0][0]      # the first words after them were not made out: they end at the first stop
            b = [on, end]
            if len(A) == 2:                                    # two ayahs of letters (surah 42): the deepest stop between them
                c = [x for x in rest if not last or x[1] < last[-1][1] - .4]; m = max(c, key=lambda x: x[3]) if c else None
                self.names += [(s, A[0], on + .1, (m[0] if m else on + (end - on) * .3)), (s, A[1], (m[2] if m else on + (end - on) * .3) + .1, end)]
            else: self.names.append((s, A[0], on + .1, end))
            if end - on < 1.0 or ib is None: self.odd.append((s, round(on, 2), round(end, 2), [round(v, 2) for v in sims]))
    def mix(self):
        """for every phrase the transcription that fits the text better"""
        c = self.cut; sc = []; keep = {}
        for n, X in (("a", self.A), ("b", self.B)):
            i = np.clip(np.searchsorted(c, X.t, "right") - 1, 0, len(c) - 2); good = np.bincount(i, X.good, len(c) - 1); allh = np.bincount(i, minlength=len(c) - 1)
            # letters of the text that were passed over inside the phrase count as mistakes too
            lost = np.zeros(len(c) - 1); same = (i[1:] == i[:-1]) & (X.at[1:] >= 0) & (X.at[:-1] >= 0); d = X.at[1:] - X.at[:-1] - 1; np.add.at(lost, i[1:][same & (d > 0)], np.minimum(d[same & (d > 0)], 6))
            sc.append(good - 1.5 * (allh - good) - lost); keep[n] = i
        self.pick = np.where(sc[1] >= sc[0], 1, 0); T, K, S = [], [], []
        for q, n in ((0, "a"), (1, "b")):
            t, k, p = self.raw[n]; j = np.clip(np.searchsorted(c, t, "right") - 1, 0, len(c) - 2); m = self.pick[j] == q; T.append(t[m]); K.append(k[m]); S.append(np.full(m.sum(), q))
        T, K, S = map(np.concatenate, (T, K, S)); o = np.argsort(T, kind="stable"); self.rt, self.rk, self.rs = T[o], K[o], S[o]; marks = list(c[self.strong]); self.asked = 0
        f = f"{self.lab}/{self.rec}/ask{self.n}.npz"
        if os.path.exists(f):                                  # what was heard when the silent stretches were played by themselves
            z = np.load(f); T, K, S = [self.rt], [self.rk], [self.rs]
            for i, (a, b) in enumerate(z["q"]):
                m = (z["i"] == i) & (z["w"] == 0); t, kk = z["t"][m] * .02, z["k"][m]; j = (t > a + .1) & (t < b - .14)
                for _, _, x, y in self.names: j &= ~((t >= x - .4) & (t <= y + .4))      # what he writes for letters that are read by their names is guessed
                t, kk = t[j], kk[j]
                if (RED[kk] > 0).sum() < 3 or ((self.rt > a) & (self.rt < b - .1)).sum() > 2: continue
                T.append(t); K.append(kk); S.append(np.full(len(t), 2)); marks += [float(t[0]) - .1, b - .22]; self.asked += 1
            T, K, S = map(np.concatenate, (T, K, S)); o = np.argsort(T, kind="stable"); self.rt, self.rk, self.rs = T[o], K[o], S[o]
        self.X = Path(self.W, self.rt, self.rk, np.array(sorted(marks)), weak=c[~self.strong])
