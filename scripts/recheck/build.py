"""New cuts, word times, repeats and joined ayahs for one recording, from what was heard; the present data keeps its (finer) word times where both agree."""
import sys;sys.path.insert(0,"/tmp/rl")
from st import *
import st as ST, copy
FR = .02
def smooth(dv): return np.convolve(np.pad(dv.astype(float), 1, mode="edge"), np.ones(3) / 3, "valid")
SPAN, DIPS = 50, True
class Sound:
    def __init__(self, h): self.e = smooth(h.dv); self.n = len(self.e); self.h = h
    def pause(self, te, t):
        """between the last letter before a pause (te) and the first letter after it (t), in seconds -> (the sound of before has gone, quietest moment, the voice begins)"""
        e = self.e; i0, i1 = max(0, int(te / FR)), min(self.n - 1, int(t / FR) + 1)
        if i1 - i0 < 3: m = (te + t) / 2; return m, m, m
        s = e[i0:i1 + 1]; pk1 = e[max(0, i0 - 15):i0 + 8].max(); pk2 = e[max(0, i1 - 5):min(self.n, i1 + 25)].max(); q = np.convolve(s, np.ones(5) / 5, "same"); q[:2] = q[2] if len(q) > 4 else q[:2]; q[-2:] = q[-3] if len(q) > 4 else q[-2:]
        b = max(q.min(), pk2 - SPAN); low = np.nonzero(q <= max(b, q.min()) + 1.5)[0]; bl, bf = int(low[-1]), int(low[0])      # digital silence between two takes is no measure for what is quiet
        th = b + max(3.0, .42 * (pk2 - b)); j = len(s) - 1; vo = self.h.vo[i0:i1 + 1]
        # the voice may begin a little after the moment that the listener gives for its first letter only when the sound is still low there
        while j > bl and s[j] < th and j > len(s) - 6: j -= 1
        while j > bl:                                          # back to where the sound begins; a dip of a moment (between two letters) is no beginning
            if s[j - 1] >= th: j -= 1; continue
            g = next((g for g in range(2, 6) if DIPS and j - g > bl and s[j - g] >= th + 3 and s[j - g:j].min() >= th - 8), 0)
            if not g: break
            j -= g
        k = j                                                  # a breath drawn before the voice is loud but has no pitch; a consonant like q or s has none either, but it is short
        while k < len(s) - 6 and vo[k:k + 5].mean() < 95: k += 1
        if k - j > 8 and vo[k:k + 5].mean() >= 95: j = k - 6
        th1 = b + max(3.0, .35 * (pk1 - b)); k = 0
        while k < bf and s[k:k + 4].max() >= th1: k += 1
        self.lv = (b, th, th1); return (i0 + k) * FR, (i0 + bl) * FR, (i0 + j) * FR
    def ends(self, te, t=None):
        """the end of the last sound: from there on, (the sound has gone, something else begins: the next word, or a voice that says something else)"""
        e = self.e; i0 = max(0, int(te / FR)); i1 = min(self.n, int((te + 6.0) / FR)) if t is None else min(self.n, int(t / FR) + 1)
        if i1 - i0 < 4: return te + .06, self.n * FR if t is None else t
        s = e[i0:i1]; pk = e[max(0, i0 - 15):i0 + 8].max(); b = max(s.min(), pk - SPAN); th1 = b + max(3.0, .35 * (pk - b)); k = 0
        while k < len(s) - 4 and s[k:k + 4].max() >= th1: k += 1
        m = k                                                  # the next sound: the level rises above that again, for a tenth of a second at least
        while m < len(s) - 5 and not s[m:m + 5].min() >= th1 + 2: m += 1
        return (i0 + k) * FR, (i0 + m) * FR if m < len(s) - 5 else (self.n * FR if t is None else t)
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
            on = snd.pause(te0, o0.t) if te0 is not None else (0.0, 0.0, snd.begin(o0.t)); t1 = min(max(on[2], o0.t - .5), o0.t - .02)
            pc = max(1.0, getattr(h, "pace", 1.0))
            a_ = next((q_ for q_ in A if q_[1]), None); fw = [w for w in range(o0.w) if W[w][:2] == A[0] and letters(W[w])]; far = (3.5 if a_ and late(*a_) else 2.0) * pc
            if o0.t - on[2] > far and not fw: LOG.append(("long before", A[0], round(o0.t - on[2], 1))); on = (on[0], max(on[1], o0.t - far - .1), o0.t - far)      # an audience or an echo that never gets quiet is no voice of the reciter
            if not hasattr(snd, "lv"): snd.lv = (0, 0, 0)
            st = max(0.0, min(max(min(on[0], on[2] - .04), snd.lead(on[2], LEADIN)), t1 - .04)); st = max(st, te0 + .02) if te0 is not None else st
            nx = PH[q + 1][0].t if q + 1 < len(PH) else None; gone, other = snd.ends(o1.te, nx); lim = nx if nx is not None else h.meta["dur"]
            lw = [w for w in range(o1.w + 1, len(W)) if W[w][:2] == A[-1] and letters(W[w])]
            if lw and not (n + 1 < len(UL) and UL[n + 1][0][0] == A[-1]):      # its last words were not heard, but they are read: go on over the sounds that follow
                need = o1.te + .5 + .3 * sum(len(letters(W[w])) for w in lw); LOG.append(("last words not heard", A[-1], len(lw), round(o1.te, 1)))
                while other < min(need, lim - .3): gone, other = snd.ends(other + .12, nx)
            if fw and te0 is not None and o0.t - te0 > .9:     # its first words were not heard: begin where the sound begins after the deepest quiet
                e_ = snd.e[int(te0 / FR):int(o0.t / FR) + 1]; b_, th_, _ = snd.lv; j_ = int(on[1] / FR) - int(te0 / FR)
                while j_ < len(e_) - 1 and e_[j_] < th_: j_ += 1
                o_ = (int(te0 / FR) + j_) * FR; LOG.append(("first words not heard", A[0], len(fw), round(on[2], 2), round(o_, 2)))
                if o_ < on[2] - .1: on = (on[0], on[1], o_); st = max(te0 + .02, min(max(min(on[0], o_ - .04), snd.lead(o_, LEADIN)), o_ - .04)); t1 = o_
            en = max(min(gone + (TAIL if nx is not None else .8), other - .04, h.meta["dur"], o1.te + 3.5 * pc + (.5 + .3 * sum(len(letters(W[w])) for w in lw) if lw else 0)), o1.te + .06)
            yield_.append(dict(A=A, p=p, q=q, on=on, te0=te0, t0=o0.t, te=o1.te, nx=nx, st=st, en=en, gone=gone, other=other))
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
