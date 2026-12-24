"""New cuts, word times, repeats and joined ayahs for one recording, from what was heard; the present data keeps its (finer) word times where both agree."""
import sys;sys.path.insert(0,"/tmp/rl")
from st import *
import st as ST, copy
FR = .02
def smooth(dv): return np.convolve(np.pad(dv.astype(float), 1, mode="edge"), np.ones(3) / 3, "valid")
SPAN, DIPS = 50, True
CLOSE = set("ءأإؤئبتجدطقكثحخفهةضسشصزذظ")      # letters in which the voice falls
_IS = {}
def opening(q):
    """the beginning of a word up to the first letter that closes the mouth: (how long the voice is there at an ordinary pace, how many letters stand before it); (0, 0): none soon. q: (surah, ayah, word)"""
    s, a, i = q
    if a == 0: return 0, 0
    if (s, a, i) not in _IS:
        x = [w for w in ST._U[s - 1][a - 1].split() if any(map(ST._B, w))][i:i + 3]; L = []
        for w in x:
            for c in w:
                if ST._B(c): L.append([c, ""])
                elif L: L[-1][1] += c
        t = 0.0; r = (0, 0); k = 1
        for n, (c, m) in enumerate(L):
            v = any(z in "\u064b\u064c\u064d\u064e\u064f\u0650\u0656\u0657\u065e" for z in m); lg = "\u0670" in m; sh = "\u0651" in m
            if n == 0: t = .1 if c == "\u0671" else .18; t += .2 if lg else 0; t += .8 if "\u0653" in m else 0; continue
            if c == "\u0671": continue
            if c in "اويى" and not v and not sh and "\u06e1" not in m: t += .2 + (.8 if "\u0653" in m else 0); k += 1; continue
            if c == "ل" and L[n - 1][0] == "\u0671" and "\u06e1" not in m and not v and not sh: k += 1; continue      # the l that is not read
            if c in CLOSE: r = (t, k); break
            t += (.18 if v else .1) + (.35 if sh and c in "نم" else .1 if sh else 0) + (.2 if lg else 0) + (.8 if "\u0653" in m else 0); k += 1
            if t > .8: break
        _IS[(s, a, i)] = r if r[0] <= .46 else (0, 0)
    return _IS[(s, a, i)]
class Sound:
    def __init__(self, h): self.e = smooth(h.dv); self.n = len(self.e); self.h = h
    def pause(self, te, t, q=None, off=0):
        """between the last letter before a pause (te) and the first letter after it (t), in seconds -> (the sound of before has gone, quietest moment, the voice begins). q: the word that begins there, off: how many of its first letters were not heard"""
        e = self.e; i0, i1 = max(0, int(te / FR)), min(self.n - 1, int(t / FR) + 1)
        if i1 - i0 < 3: m = (te + t) / 2; return m, m, m
        s = e[i0:i1 + 1]; pk1 = e[max(0, i0 - 15):i0 + 8].max(); pk2 = e[max(0, i1 - 5):min(self.n, i1 + 25)].max(); q_ = np.convolve(s, np.ones(5) / 5, "same"); q_[:2] = q_[2] if len(q_) > 4 else q_[:2]; q_[-2:] = q_[-3] if len(q_) > 4 else q_[-2:]
        b = max(q_.min(), pk2 - SPAN); low = np.nonzero(q_ <= max(b, q_.min()) + 1.5)[0]; bl, bf = int(low[-1]), int(low[0])      # digital silence between two takes is no measure for what is quiet
        th = b + max(3.0, .42 * (pk2 - b)); th2 = b + max(2.0, .3 * (pk2 - b)); j = len(s) - 1; vo = self.h.vo[i0:i1 + 1]
        # the voice may begin a little after the moment that the listener gives for its first letter only when the sound is still low there
        while j > bl and s[j] < th and j > len(s) - 6: j -= 1
        pc = max(1.0, getattr(self.h, "pace", 1.0)); fl = b + .25 * (pk2 - b)
        while j > bl:                                          # back to where the sound begins; a dip of a moment (between two letters) is no beginning
            if s[j - 1] >= th: j -= 1; continue
            # a dip of a moment, or one that does not go down as far as the stop does, after a sound as loud as the voice (an echo is softer): the word began before it
            y = next((y for y in range(j - 2, max(bl, j - 7), -1) if s[y] >= th + 3), None)
            if y is not None and s[y + 1:j].min() >= th - 8 and DIPS: j = y; continue
            y = next((y for y in range(j - 2, max(bl, j - 2 - int(.3 * pc / FR)), -1) if s[y] >= max(th, pk2 - 7) and s[y - 1] >= th), None)
            if y is not None and s[y + 1:j].min() >= fl and DIPS: j = y; continue
            break
        # the first syllable may stand apart, since the next consonant closes the mouth (wa|qaala, a|ttalaaq), and its letter is written late, after that
        if q and off: j = self.apart(s, j, b, th2, pk2, (min(6, off) * .2 + .4) * pc, 3, pc)
        elif q and opening(q)[0]:
            a = self.syllable(i0, t, q, th, th2, pc)
            if a is not None: a = min(a, len(s) - 1); j = a if a <= j or s[j:a].max() < th else j
        j = min(j, len(s) - 1)
        for _ in range(4):                                     # its soft beginning
            if j > 1 and s[j - 1] >= th2: j -= 1
        k = j                                                  # a breath drawn before the voice is loud but has no pitch; a consonant like q or s has none either, but it is short
        while k < len(s) - 6 and vo[k:k + 5].mean() < 95: k += 1
        if k - j > 8 and vo[k:k + 5].mean() >= 95: j = k - 6
        if j <= bl: q2 = q_[:max(1, j)]; bl = int(np.nonzero(q2 <= q2.min() + 1.5)[0][-1]); bf = min(bf, bl)
        th1 = b + max(3.0, .35 * (pk1 - b)); k = 0
        while k < bf and s[k:k + 4].max() >= th1: k += 1
        self.lv = (b, th, th1); return (i0 + k) * FR, (i0 + bl) * FR, (i0 + j) * FR
    def apart(self, s, j, b, th2, pk2, most, times, pc):
        """the first letters were not heard: the short sounds before j, each with no more than a closure after it, belong to the word"""
        for _ in range(times):
            z = j - 1                                          # the closure
            while z >= 0 and s[z] < th2: z -= 1
            if z < 0 or j - 1 - z > .34 * pc / FR: break
            a = z
            while a > 0 and s[a - 1] >= th2: a -= 1
            if a <= 0 or z - a < 1 or (len(s) - 1 - a) * FR > most: break
            y = a - 1                                          # and before it the stop
            while y >= 0 and s[y] < th2: y -= 1
            if a - 1 - y < 3 or s[a:z + 1].max() < s[y + 1:a].min() + max(3.0, .2 * (pk2 - b)): break
            j = a
        return j
    def syllable(self, i0, t, q, th, th2, pc):
        """where the voice begins when the first syllable stands apart: the closure lies right before the moment of the letter that closes, the syllable before that, and a stop before both. In frames from i0, or None"""
        r, n = opening(q); T, K = self.h.raw["b"][:2]; i = int(np.searchsorted(T, t - .05)); e = self.e
        while i < len(T) and RED[K[i]] == 0: i += 1
        if i >= len(T) or abs(T[i] - t) > .13:
            T, K = self.h.raw["a"][:2]; i = int(np.searchsorted(T, t - .05))
            while i < len(T) and RED[K[i]] == 0: i += 1
        for _ in range(n):
            i += 1
            while i < len(T) and RED[K[i]] == 0: i += 1
        if i >= len(T) or T[i] - t > (r + .7) * pc: return None
        k = min(self.n - 1, int(T[i] / FR) + 1); lo = k - int(.28 * pc / FR)
        while True:                                            # the closure z..k; what is heard of that letter when the mouth opens again comes after it
            while k > lo and e[k] >= th: k -= 1
            if e[k] >= th or k <= lo: return None
            z = k
            while z > i0 and e[z - 1] < th: z -= 1
            if k - z + 1 >= 3: break
            k = z - 1
        if (k - z + 1) * FR > .36 * pc or z * FR < t - .26 * pc: return None      # a longer quiet, or one that lies well before the first letter, is the stop itself
        for lv in (th, (th + th2) / 2, th2, th + 2):           # the syllable: a..z; an echo or a noise before it can be as loud as its soft beginning
            a = z
            while a > i0 and (e[a - 1] >= lv or a - 2 > i0 and e[a - 2] >= max(lv, th)): a -= 1
            if a <= i0 or not max(.035, .25 * r) <= (z - a) * FR <= 2.0 * r * pc + .08 or e[a:z].max() < th: continue
            y = a
            while y > i0 and e[y - 1] < lv: y -= 1             # the stop before it
            if a - y >= 3: return a - i0
        return None
    def ends(self, te, t=None):
        """the end of the last sound: from there on, (the sound has gone, something else begins: the next word, or a voice that says something else)"""
        e = self.e; i0 = max(0, int(te / FR)); i1 = min(self.n, int((te + 6.0) / FR)) if t is None else min(self.n, int(t / FR) + 1)
        if i1 - i0 < 4: return te + .06, self.n * FR if t is None else t
        s = e[i0:i1]; pk = e[max(0, i0 - 15):i0 + 8].max(); b = max(s.min(), pk - SPAN); th1 = b + max(3.0, .35 * (pk - b)); k = 0
        while k < len(s) - 4 and s[k:k + 4].max() >= th1: k += 1
        while True:
            m = k                                              # the next sound: the level rises above that again, for a tenth of a second at least
            while m < len(s) - 5 and not s[m:m + 5].min() >= th1 + 2: m += 1
            z = m
            while z < len(s) - 1 and s[z:z + 3].max() >= th1: z += 1
            # a short sound that follows at once is the end of the word: the echo of a closed letter (qalqalah: ahad, al-falaq)
            if m < len(s) - 5 and m - k <= 13 and z - m <= 18 and (t is None or (i0 + z) * FR < t - .45): k = z; continue
            break
        return (i0 + k) * FR, (i0 + m) * FR if m < len(s) - 5 else (self.n * FR if t is None else t)
    def trim(self, st, en, on, te):
        """no long silence at the beginning or at the end of a piece"""
        e = self.e; i, j = max(0, int(st / FR)), min(self.n, int(en / FR)); w = e[max(0, i - 250):j + 250]
        if j - i < 20: return st, en
        hi, lo, h9 = np.percentile(w, [75, 5, 93]); hi = max(hi, h9 - 8); lo = max(hi - 50, lo); th = lo + .3 * (hi - lo); m = e[i:j] >= th
        if hi - lo < 12: return st, en
        r = np.nonzero(np.convolve(m, np.ones(5), "valid") >= 5)[0]
        if len(r) == 0: return st, en
        a, b = (i + int(r[0])) * FR, (i + int(r[-1]) + 5) * FR
        if a - st > .75: st = a - .5
        if en - b > (1.4 if b + 1.3 > te + .2 else 2.0): en = b + 1.3      # (the last letter can have been written late, in the silence)
        return st, en
    def lead(self, on, most):
        """how far before the voice the cut may lie: not further back than the end of another sound"""
        e = self.e; i = max(0, min(self.n - 1, int(on / FR) - 1)); b, th, _ = self.lv; lo = max(0, int((on - most) / FR))
        while i > lo and e[i - 1] < th + 1: i -= 1
        return i * FR
    def begin(self, t):
        """the voice begins before the first letter of the file"""
        return self.pause(max(0.0, t - 2.5), t)[2] if t > .3 else 0.0
LEADIN, TAIL = .40, 1.6
RF = "/tmp/rl/rules.json"
def save_rule(rec):
    R = json.load(open(RF)) if os.path.exists(RF) else {}; R[rec] = RULES[rec]; json.dump(R, open(RF, "w"), indent=0)
def load_rule(rec):
    R = json.load(open(RF)) if os.path.exists(RF) else {}
    if rec in R: RULES[rec] = R[rec]
AUDIENCE = ("minshawi_mjw", "tablawi_mjw", "banna_mjw")
def gather(h, snd, Y, pc):
    """a voice between two pieces that lies near one of them belongs to it: the rest of a word after a closed letter (al-mut|taqiin), or a first syllable that was not made out (fa-kul|lan)"""
    e = snd.e; n = len(e)
    for x, y in zip(Y, Y[1:]):
        if y["p"] != x["q"] + 1 or y["st"] - x["en"] < .25: continue
        i0, i1 = max(0, int((x["en"] - 4) / FR)), min(n, int((y["st"] + 4) / FR)); w = e[i0:i1]; hi, lo, h9 = np.percentile(w, [75, 5, 93]); hi = max(hi, h9 - 8); lo = max(hi - 50, lo); th = lo + .45 * (hi - lo)
        if hi - lo < 15: continue
        m = e[int((x["en"] - 2.0) / FR):int((y["st"] + 2.0) / FR)] >= th; b0 = int((x["en"] - 2.0) / FR); R = []; i = 0
        while i < len(m):                                      # the stretches of voice around the gap
            if not m[i]: i += 1; continue
            j = i
            while j + 1 < len(m) and (m[j + 1] or j + 5 < len(m) and m[j + 2:j + 6].any()): j += 1
            if j - i >= 4: R.append([(b0 + i) * FR, (b0 + j + 1) * FR])
            i = j + 1
        M = [r for r in R if r[0] > x["en"] - .3 and r[1] < y["st"] + .3 and r[1] - r[0] >= .16]
        lft = [r[1] for r in R if r[0] <= x["en"] - .3]; rgt = [r[0] for r in R if r[1] >= y["st"] + .3]
        l, g = max(lft + [x["te"]]), min(rgt + [y["t0"]])
        while M:
            dl, dr = M[0][0] - l, g - M[-1][1]
            if dl <= .75 * pc and dl < .7 * (g - M[0][1]): l = M[0][1]; x["en"] = min(l + .5, (M[1][0] if len(M) > 1 else y["st"]) - .02); M.pop(0); continue
            if dr <= .75 * pc and dr < .7 * (M[-1][0] - l): g = M[-1][0]; y["st"] = max(g - .35, x["en"] + .02); y["on"] = (y["on"][0], y["on"][1], g); M.pop(); continue
            break
def fits(h, q0, q1, t0, t1):
    """how many of the letters heard between two moments fit (the end of the ayah q0, the beginning of the ayah q1)"""
    W = h.W; A1 = [c for w in W if w[:2] == q1 for c in letters(w)][:14]; A0 = [c for w in W if w[:2] == q0 for c in letters(w)][-14:]; best = [0, 0]
    for n in "ab":
        T, K = h.raw[n][:2]; L = [int(RED[k]) for t, k in zip(T, K) if t0 <= t <= t1 and RED[k]]
        for z, A in enumerate((A0, A1)):
            P = [0] * (len(A) + 1)
            for c in L:
                R = [0]
                for i, d in enumerate(A): R.append(max(P[i + 1], R[-1], P[i] + (c == d)))
                P = R
            best[z] = max(best[z], P[-1])
    return best
SAJDA = {(7, 206), (13, 15), (16, 50), (17, 109), (19, 58), (22, 18), (22, 77), (25, 60), (27, 26), (32, 15), (38, 24), (41, 37), (41, 38), (53, 62), (84, 21), (96, 19)}      # after these the imam says the takbir and goes down
def fill(h, snd, Y):
    """a sound as loud as the voice, between two pieces that follow each other, is the held end of the first (daalluuun, wakiilaaa) or the beginning of the second"""
    e = snd.e; n = 0
    for x, y in zip(Y, Y[1:]):
        if y["p"] != x["q"] + 1 or y["st"] - x["en"] < .15 or x["A"][-1] in SAJDA or y["A"][0] != (x["A"][-1][0], x["A"][-1][1] + 1): continue
        i, j = int(x["en"] / FR), int(y["st"] / FR); hi = np.percentile(e[max(0, i - 300):j + 300], 85); R_ = RULES[h.rec]; ty = R_.get("per", {}).get(str(h.n), R_.get("typ", 16.0)); m = np.concatenate([[False], e[i:j] >= hi - min(7.0, .35 * ty), [False]]); d = np.nonzero(np.diff(m.astype(int)))[0].reshape(-1, 2)
        if any((b - a) * FR > 1.3 * max(1.0, getattr(h, "pace", 1.0)) for a, b in d): continue      # so much is no sound that is held: something else was said
        for a, b in [(i + a, i + b) for a, b in d if b - a >= 8]:
            if b * FR <= x["en"] or a * FR >= y["st"]: continue
            f0, f1 = fits(h, x["A"][-1], y["A"][0], a * FR - .1, b * FR + .1); t0 = max(b * FR + .02, y["t0"])
            da, db = e[min(a, int(x["te"] / FR)):a + 1].min(), e[b:max(b + 1, int(t0 / FR))].min(); first = f0 > f1 or f0 == f1 and a * FR - x["te"] <= max(.12, y["t0"] - b * FR)
            if da >= hi - max(10, .5 * min(ty, 30.0)) and da > db + 4: first = True     # no stop between the last letter and this sound: it is held for so long
            elif db >= hi - 10 and db > da + 4 and f0 <= f1: first = False
            if first: x["own"] = b * FR; c = b + int(np.argmin(e[b:max(b + 1, int(t0 / FR) - 2)])); x["en"] = min(max(x["en"], min(b * FR + .5, c * FR)), y["st"])
            else: k = min(a, int(x["te"] / FR) + 1); c = k + int(np.argmin(e[k:a + 1])); y["st"] = max(x["en"], c * FR); y["on"] = (y["on"][0], c * FR, a * FR)
            n += 1; h.fill = getattr(h, "fill", []) + [(x["A"][-1], "end" if first else "beginning", round(a * FR, 2), round(b * FR, 2), (f0, f1), (int(da), int(db)))]
            if not first: break
    return n
def before(snd, x, y, pc):
    """does the voice go on back from the cut to a stop, over sounds that were given to the ayah before (or to none)? Then it begins after that stop: (quietest moment, the voice begins)"""
    e = snd.e; n = len(e); i = min(n - 1, int(y["st"] / FR)); w = e[max(0, i - 400):i + 400]; hi, h9 = np.percentile(w, [75, 93]); hi = max(hi, h9 - 8); lo = max(hi - 50, np.percentile(w, 5))
    if hi - lo < 14: return None
    th = max(lo + .45 * (hi - lo), hi - 24); need = int(.34 * pc / FR); lim = max(0, int((y["st"] - 6.0 * pc) / FR), int((x["st"] + .5) / FR) if x else 0)
    dip = e[max(0, i - 6):i + 7].min() < th - 3; j = i; q = 0  # (the cut can lie where the mouth is closed for a moment, after the first syllable)
    while dip and j < i + 15 and e[j] < th: j += 1
    while j > lim:                                             # back to where it was quiet for longer than a closed mouth
        j -= 1
        if e[j] < th: q += 1
        else: q = 0
        if q > need: break
    if q <= need: return None
    o = j + q                                                  # the voice begins
    if y["st"] - o * FR < .2 or np.convolve(e[o:max(o + 5, i)], np.ones(5) / 5, "valid").max() < hi - 15: return None      # (a breath is softer)
    return j + int(np.argmin(e[j:o])), o, dip
def back(h, snd, Y, pc):
    """beginnings that lie in the voice: put back to the stop before it"""
    n = 0
    for x, y in zip(Y, Y[1:]):
        if y["p"] != x["q"] + 1 or y["A"][0][1] == 0 or x["A"][-1] in SAJDA or y["A"][0] != (x["A"][-1][0], x["A"][-1][1] + 1): continue      # (nor over an ayah that was not heard)
        b = before(snd, x, y, pc)
        if not b: continue
        o = b[1] * FR
        if x.get("own", 0) > o: continue
        f0, f1 = fits(h, x["A"][-1], y["A"][0], o - .1, y["st"] + .1)
        if not (f1 > f0 or f1 == f0 and x["te"] <= o + .05): continue
        h.back = getattr(h, "back", []) + [(y["A"][0], round(y["st"], 2), round(o, 2), (f0, f1), round(x["te"], 2))]
        y["st"] = max(b[0] * FR, o - LEADIN, x["st"] + .3); y["on"] = (y["on"][0], b[0] * FR, o); n += 1
        if x["en"] > y["st"]: x["en"] = y["st"]; x["st"], x["en"] = snd.trim(x["st"], x["en"], x["on"][2], min(x["te"], x["en"] - .1))
    return n
def build(rec, only=None, log=None):
    D = data(rec); N = copy.deepcopy(D); F = files(D); LOG = []; OFFS = []; HH = {}
    todo = [k for k, (u, d, ay) in enumerate(F) if not (only and not any(q[0] in only for q in ay)) and os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz")]
    load_rule(rec)
    if not only:                                               # first the depth of its stops, then everything with that
        if rec not in RULES: calib(rec, [Heard(rec, k, F[k][2]) for k in todo[::3]]); save_rule(rec)
    for k in todo: HH[k] = Heard(rec, k, F[k][2])
    if not only: calib(rec, HH.values()); save_rule(rec)
    for k in todo: HH[k] = (HH[k], run(HH[k]))
    # how much later than the word's start the listener writes its first letter
    for k in todo:
        h, (O, PH, U) = HH[k]
        for o in O[::7]:
            s, a, i = h.W[o.w]
            if a and o.off == 0 and D[str(s)]["segs"][a - 1]:
                w = D[str(s)]["w"][a - 1]
                if w and abs(o.t - w[i]) < .6: OFFS.append(o.t - w[i])
    OFF = float(np.median(OFFS)) if OFFS else .2
    for k in todo:
        h, (O, PH, U) = HH[k]; snd = Sound(h); W = h.W
        if U is None: LOG.append(("no way", k)); continue
        P = [(U_[0], U_[1]) for U_ in U]; ends = []                                     # phrases -> sound
        prev_te = lambda p: PH[p - 1][-1].te if p else None
        # units in order with their first and last phrase; ayahs that have no letters at all are put in afterwards
        tim = {}
        for A, pq in P:
            if pq is None: LOG.append(("not heard", A[0])); continue
            p, q = pq; o0, o1 = PH[p][0], PH[q][-1]
            tim[(A[0], A[-1])] = (p, q)
        yield_ = []; UL = [(A, pq) for A, pq in P if pq]
        for n, (A, (p, q)) in enumerate(UL):
            o0, o1 = PH[p][0], PH[q][-1]; te0 = PH[p - 1][-1].te if p else None
            s0, a0 = A[0]; f = W[o0.w]
            on = snd.pause(te0, o0.t, f, o0.off) if te0 is not None else (0.0, 0.0, snd.begin(o0.t)); t1 = min(max(on[2], o0.t - .5), o0.t - .02)
            pc = max(1.0, getattr(h, "pace", 1.0))
            a_ = next((q_ for q_ in A if q_[1]), None); fw = [w for w in range(o0.w) if W[w][:2] == A[0] and letters(W[w])]; far = (3.5 if a_ and late(*a_) else 2.0) * pc
            i_ = max(0, int(on[2] / FR)); e2 = snd.e[max(0, i_ - 250):i_ + 250]; clear = i_ > 25 and np.percentile(snd.e[i_ - 25:i_ - 3], 80) < np.percentile(e2, 75) - 20      # a real silence before it: then it is the beginning, however long the first syllable is held
            if clear: far = 6.0 * pc
            if o0.t - on[2] > far and not fw: LOG.append(("long before", A[0], round(o0.t - on[2], 1))); on = (on[0], max(on[1], o0.t - far - .1), o0.t - far)      # an audience or an echo that never gets quiet is no voice of the reciter
            if not hasattr(snd, "lv"): snd.lv = (0, 0, 0)
            st = max(0.0, min(max(min(on[0], on[2] - .04), snd.lead(on[2], LEADIN)), t1 - .04)); st = max(st, te0 + .02) if te0 is not None else st
            nx = PH[q + 1][0].t if q + 1 < len(PH) else None; gone, other = snd.ends(o1.te, nx); lim = nx if nx is not None else h.meta["dur"]
            lw = [w for w in range(o1.w + 1, len(W)) if W[w][:2] == A[-1] and letters(W[w])]
            if lw and not (n + 1 < len(UL) and UL[n + 1][0][0] == A[-1]):      # its last words were not heard, but they are read: go on over the sounds that follow
                need = o1.te + .5 + .3 * sum(len(letters(W[w])) for w in lw); LOG.append(("last words not heard", A[-1], len(lw), round(o1.te, 1)))
                while other < min(need, lim - .3): gone, other = snd.ends(other + .12, nx)
            miss = o1.n - 1 - o1.offe if o1.n > 2 else 0
            if miss >= 1 and not lw and (W[o1.w][:2] not in MUQ or W[o1.w][2]):      # the last letters of its last word were not made out: a closed letter before them is not the end
                need = o1.te + (.2 + .2 * miss) * pc; k_ = 0
                while other < min(need, lim - .3) and k_ < 4: gone, other = snd.ends(other + .12, nx); k_ += 1
            if fw and te0 is not None and o0.t - te0 > .9:     # its first words were not heard: begin where the sound begins after the deepest quiet
                e_ = snd.e[int(te0 / FR):int(o0.t / FR) + 1]; b_, th_, _ = snd.lv; j_ = int(on[1] / FR) - int(te0 / FR)
                while j_ < len(e_) - 1 and e_[j_] < th_: j_ += 1
                o_ = (int(te0 / FR) + j_) * FR; LOG.append(("first words not heard", A[0], len(fw), round(on[2], 2), round(o_, 2)))
                if o_ < on[2] - .1: on = (on[0], on[1], o_); st = max(te0 + .02, min(max(min(on[0], o_ - .04), snd.lead(o_, LEADIN)), o_ - .04)); t1 = o_
            en = max(min(gone + (TAIL if nx is not None else .8), other - .04, h.meta["dur"], o1.te + 3.5 * pc + (.5 + .3 * sum(len(letters(W[w])) for w in lw) if lw else 0)), o1.te + .06)
            st, en = snd.trim(st, en, on[2], o1.te)
            yield_.append(dict(A=A, p=p, q=q, on=on, te0=te0, t0=o0.t, te=o1.te, nx=nx, st=st, en=en, gone=gone, other=other))
        if rec not in AUDIENCE: gather(h, snd, yield_, max(1.0, getattr(h, "pace", 1.0))); fill(h, snd, yield_); back(h, snd, yield_, max(1.0, getattr(h, "pace", 1.0)))
        for x, y in zip(yield_, yield_[1:]):                   # two that follow each other do not share a moment
            if y["p"] == x["q"] + 1: x["en"] = min(x["en"], y["st"])
        HH[k] = (h, (O, PH, U), yield_, snd, OFF)
    return D, N, F, HH, OFF, LOG
if __name__ == "__main__":
    rec = sys.argv[1]; D, N, F, HH, OFF, LOG = build(rec); print(rec, "offset", round(OFF, 3), LOG[:10])
    L = []; T = []; G = []
    for k, v in HH.items():
        if len(v) < 3: continue
        h, (O, PH, U), Y, snd, _ = v
        for x, y in zip(Y, Y[1:]):
            if y["p"] == x["q"] + 1 and y["A"][0][1] > 1: a, b, c = y["on"]; L.append(c - x["te"]); T.append(c - b); G.append(y["t0"] - c)
    for n, x in (("last letter -> next voice", L), ("quietest -> voice", T), ("voice -> first letter", G)): print("  ", n, np.percentile(x, [1, 5, 25, 50, 75, 95, 99]).round(2).tolist())
