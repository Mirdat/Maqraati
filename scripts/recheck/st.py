"""From what was heard to ayahs: where each one begins and ends, which are joined, the words in the order of reading."""
import sys;sys.path.insert(0,"/tmp/rl")
from rl import *
from border import quiet
class Occ:
    __slots__ = ("w", "t", "off", "te", "good", "n", "offe", "p", "ph")
    def __init__(self, r, p): self.w, self.t, self.off, self.te, self.good, self.n, self.offe = r; self.p = p; self.ph = 0
    def __repr__(self): return f"{self.w}@{self.t:.2f}"
# when is there a stop between two ayahs? n: how long it stays quiet (0: 0.1 s, 1: 0.2 s), sure: dB below what is around it that decide by themselves, dip: with a gap between the letters
RULES = collections.defaultdict(lambda: dict(n=1, gap=.55, dip=8.5, sure=9.5, mid=12.0), ranjdar=dict(n=0, gap=9, dip=99, sure=13.5, mid=13.5))
def low(h, te, t, q, lead=.1):
    """for how long the sound stays low between the last letter of an ayah and the first of the next (s): in the lower part of the way between the quietest place and the voice around it. q: what quiet() found"""
    dv = h.dv; d, at = q[0]; i0, i1 = max(0, int((te - lead) * 50)), min(len(dv), int((t + .12) * 50)); ref = float(np.percentile(dv[max(0, i0 - 100):i1 + 100], 75)); fl = min(int(dv[max(0, at - 100):at + 1].max()), int(dv[at:at + 100].max())) - float(d)
    if ref - fl < 4: return 0.0, 200.0
    e = np.convolve(dv[max(0, i0 - 2):i1 + 2].astype(float), np.ones(3) / 3, "same"); m = e < fl + .4 * (ref - fl); end = (t - .1) * 50 - max(0, i0 - 2); best = (0, 0); i = 0
    while i < len(m) and i < end:                              # what begins later belongs to the next word
        if not m[i]: i += 1; continue
        j = i
        while j + 1 < len(m) and (m[j + 1] or j + 2 < len(m) and m[j + 2]): j += 1
        best = max(best, (j - i + 1, -i)); i = j + 1
    o = max(0, i0 - 2) - best[1]; return best[0] * .02, float(h.vo[o + 2:o + max(3, best[0])].mean()) if best[0] else 200.0      # and how much of it has a pitch
_U = json.load(open(R0 + "quran.json"))["t"]; _B = lambda c: "\u0621" <= c <= "\u064a" or c == "\u0671"; _E = {}
def between(s, a):
    """how much time may lie between the last letter of this ayah and the first of the next when they are read without a stop (s, at an ordinary pace):
    little after a short vowel, more where a nasal sound is held, or a long vowel, most where that is followed by a hamza"""
    if a >= NAY[s - 1]: return .35
    if (s, a) not in _E:
        x = [w for w in _U[s - 1][a - 1].split() if any(map(_B, w))][-1]; y = next(w for w in _U[s - 1][a].split() if any(map(_B, w))); y0 = next(c for c in y if _B(c)); t = [c for c in x if _B(c) or c in "\u064b\u064c\u064d\u064e\u064f\u0650\u0656\u0657\u065e\u0670"]
        nasal = any(c in "\u0656\u0657\u065e" for c in t[-2:]) and y0 not in "لر"; tan = any(c in "\u064b\u064c\u064d\u0656\u0657\u065e" for c in t[-2:]); long = t[-1] in "اىيوآ\u0670" and not tan
        m = [c for c in y if _B(c) or c == "\u0651"][1:]; m = m[1:] if y0 == "\u0671" and m[:1] == ["ل"] else m; late = .5 if len(m) > 1 and m[0] in "نم" and m[1] == "\u0651" else 0      # inna, ammaa, an-naar: the first letter is written late there
        _E[(s, a)] = (1.0 if nasal else (2.2 if y0 in "أإءآ" else .6) if long else .35) + late
    return _E[(s, a)]
def late(s, a):
    """does the ayah begin with a held n or m (inna, ammaa, an-naar)? Its first letter is written late"""
    y = next(w for w in _U[s - 1][a - 1].split() if any(map(_B, w))); m = [c for c in y if _B(c) or c == "\u0651"]; y0 = m[0]; m = m[1:]; m = m[1:] if y0 == "\u0671" and m[:1] == ["ل"] else m
    return len(m) > 1 and m[0] in "نم" and m[1] == "\u0651"
def edges(h, O): return [(x, y, quiet(h.dv, int(x.te / .02), int(y.t / .02) + 1)) for x, y in zip(O, O[1:]) if y.w == x.w + 1 and h.W[x.w][0] == h.W[y.w][0] and h.W[x.w][1] != h.W[y.w][1] and h.W[x.w][1]]
DEEP = {"tablawi_mjw": (40.0, {})}
def calib(rec, HS):
    """how deep the stops of this recording are: a dry studio recording falls much further than one with an echo; also file by file"""
    d = []; per = {}
    for h in HS:
        v = [q[1][0] for _, _, q in edges(h, occs(h))]; d += v
        if len(v) >= 25: per[str(h.n)] = round(max(float(np.median(v)), .85 * float(np.percentile(v, 75))), 1)      # where many are joined the middle one is no stop
    d = np.array(d); typ = float(np.median(d[d >= 11])) if (d >= 11).sum() > 20 else 16.0
    if rec not in ("ranjdar",): RULES[rec] = dict(n=1, gap=.55, dip=max(8.5, .42 * typ - 1), sure=max(9.5, .42 * typ), mid=max(10.0, .62 * typ), typ=round(typ, 1), per=per)
    if rec in DEEP:                                            # read before an audience: so many ayahs are joined that the middle of all the dips is no stop. How deep the real stops are was measured where he waits for a second or more
        t_, p_ = DEEP[rec]; RULES[rec] = dict(n=1, gap=.55, dip=.42 * t_ - 1, sure=.42 * t_, mid=max(10.0, .62 * typ), typ=t_, per=p_)
    return RULES[rec]
MJW = ("minshawi_mjw", "banna_mjw", "tablawi_mjw")
ON = {("banna_mjw", 51, 26), ("banna_mjw", 80, 15), ("banna_mjw", 37, 123)}           # read on, as the ear and the loudness say
def stopped(h, x, y, q):
    """does he stop between these two ayahs? > 0: yes. How far the sound falls, and for how long it stays low; in doubt they count as joined: better two ayahs together than a cut in the voice"""
    RU = RULES[h.rec]; z = h.dv[int(x.te / .02):int(y.t / .02) + 1] <= 15; need = 2 if RU.get("typ", 16.0) < 45 else 5
    if len(z) >= need and np.convolve(z, np.ones(need), "valid").max() >= need: return 2.0      # no sound at all for a moment: two takes were put together here
    if hush(h.ds, x.te - .04, y.t + .04, 25): return 2.0       # half a second near the quiet of the room (a silence of many seconds has no voice around it to be measured against)
    if RU["n"] == 0: return q[0][0] - RU["sure"]
    typ = RU.get("per", {}).get(str(h.n), RU.get("typ", 16.0)); gap = y.t - x.te
    if h.rec in MJW:                                           # a melody: a last syllable that is held and sung on over the border takes time, but it is no stop
        i0, i1 = int(x.te * 50), int(y.t * 50); ref = float(np.percentile(h.dv[max(0, i0 - 300):i1 + 300], 80)); gap -= .02 * int((h.dv[i0:i1] >= ref - (4 if h.rec == "tablawi_mjw" else 7)).sum()); typ = max(typ, .6 * RU.get("typ", 16.0))
    if not hasattr(h, "near"): E = edges(h, occs(h)); h.near = (np.array([p.te for p, _, _ in E]), np.array([v[1][0] for _, _, v in E], float))
    if len(h.near[0]) >= 9 and h.rec not in MJW: i = int(np.searchsorted(h.near[0], x.te)); typ = min(typ, max(8.0, float(np.percentile(h.near[1][max(0, i - 9):i + 10], 80))))      # how deep the stops are around here: an echo or another room can come within a file
    if not hasattr(h, "pace"): g = np.diff(h.rt); g = g[(g > 0) & (g < 1.2)]; h.pace = float(np.clip(g.mean() / .125, .6, 3)) if len(g) > 50 else 1.0
    w = h.W[x.w]; most = between(w[0], w[1]) * h.pace if w[1] else .35 * h.pace
    typ = min(typ, 45.0)
    # a quiet moment that is followed by a loud voice for long before the first letter of the next ayah lies within the last word (yash|tahuuun), whose end was not made out
    at = int(q[1][1]); i1 = int(y.t * 50); ref = float(np.percentile(h.dv[max(0, i1 - 300):i1 + 300], 80))
    if w[1] and w[1] < NAY[w[0] - 1] and h.W[y.w][2] == 0 and y.off == 0 and not late(w[0], w[1] + 1) and h.rec != "tablawi_mjw" and i1 - at > 30 * max(1.0, h.pace) and int((h.dv[at:i1] >= ref - 5).sum()) > max(28 * max(1.0, h.pace), .7 * (i1 - at)):
        q2 = quiet(h.dv, max(at + 8, i1 - int(40 * max(1.0, h.pace))), i1 + 3)[1][0]
        if q2 < .35 * typ: h.why = ("within the last word", round(float(q2), 1)); return -.2
    if (h.rec,) + tuple(w[:2]) in ON: h.why = ("looked at",); return -.2
    # in a dry recording the voice goes away altogether in a stop (top: how far it falls in the deep ones around here); a sound that stays half-way is held over the border
    if len(h.near[0]) >= 9 and w[1] and w[1] < NAY[w[0] - 1]:
        i = int(np.searchsorted(h.near[0], x.te)); top = float(np.percentile(h.near[1][max(0, i - 15):i + 16], 85)); top = max(top, RU.get("typ", 16.0)) if h.rec in ("minshawi_mjw", "banna_mjw") else top
        g_ = h.dv[int(x.te * 50):int(y.t * 50) + 1]; ref_ = float(np.percentile(h.dv[max(0, int(x.te * 50) - 300):int(y.t * 50) + 300], 80))
        if RU.get("typ", 16.0) >= 26 and top >= 28 and q[1][0] < .5 * top and q[0][0] < .58 * top and (len(g_) < 10 or np.convolve(g_.astype(float), np.ones(10) / 10, "valid").min() >= ref_ - .5 * top): h.why = ("held over the border", round(float(q[1][0]), 1), round(top, 1)); return -.2
    deep = float(q[1][0]) / typ; lo, hum = low(h, x.te, y.t, q); L = min(2.5, max(-3.0, (lo - .19) / .06)); h.why = (round(typ, 1), round(deep, 2), round(lo, 2), round(most, 2), round(hum))
    if w[1] and between(w[0], w[1]) in (1.0, 1.5) and deep < .7: L = min(L, 0.0) - .3 if hum > 172 else L      # a nasal sound that is held is quieter than the voice, too, but it hums
    if deep < .5 or deep < .6 and hum > 182: L = min(L, 0.0)      # low vowels, l, m and n are quieter than an open vowel
    if lo > max(1.2, 1.5 * h.pace, 1.2 * most) and hum < 185: return 2.0      # so long a quiet is no letter that is held
    v = min(2.5, max(-3.0, (deep - .55) / .12)) + L - .3
    if lo >= .28 and hum < 150: v += min(2.0, (150 - hum) / 12) * min(1.0, (lo - .2) / .12)      # no voice in it for a third of a second: a stop in which the noise of the recording comes up
    if gap > max(2.0, 2.2 * most): return max(v, 1.0)          # far more time than any joined reading needs: there is something else to be heard in the stop (an echo, the audience)
    if gap > 1.2 * most and deep >= .3: v += min(3.0, 2 * (gap / most - 1))      # more time without a letter than a joined reading would need
    elif gap < .3: v -= 1
    return min(v, -.1) if deep < .3 else v                     # a dip that is shallow for this recording is no stop
def hush(dv, t0, t1, need=18):
    """the first silence between two moments, .36 s long at least: (from, to) in s, or None. It may go on after t1"""
    i, z = max(0, int(t0 * 50)), min(len(dv), int(t1 * 50) + 1); w = dv[max(0, i - 250):i + 250]
    if len(w) < 20 or z - i < 2: return None
    hi, lo, h9 = np.percentile(w, [75, 5, 93]); hi = max(hi, h9 - 8); lo = max(hi - 50, min(lo, np.percentile(dv[max(0, i - 1500):i + 1500:5], 4))); th = lo + .35 * (hi - lo); m = dv[i:min(len(dv), z + 1000)] < th; n = 0      # (when most of it is silence, the voice is only in the upper part)
    if hi - lo < 12: return None
    for j in range(len(m)):
        n = n + 1 if m[j] else 0
        if j - n + 1 >= z - i: return None
        if n >= need:
            r = j + 1
            while r < len(m) and m[r]: r += 1
            return (i + j - n + 1) * .02, (i + r) * .02
    return None
def pace_of(h):
    """how slowly he reads: 1 is an ordinary murattal"""
    if not hasattr(h, "pace"): g = np.diff(h.rt); g = g[(g > 0) & (g < 1.2)]; h.pace = float(np.clip(g.mean() / .125, .6, 3)) if len(g) > 50 else 1.0
    return h.pace
def held(h, t0, t1, most=6.0):
    """is it one sound that goes on from one moment to the other (muuun), without the dips that there are between syllables?"""
    if pace_of(h) > 1.3: most = 14.0                           # a melody goes up and down within a syllable, too
    e = h.dv[max(0, int(t0 * 50)):int(t1 * 50)].astype(float)
    if len(e) < 10: return True
    e = np.convolve(e, np.ones(3) / 3, "valid"); return float((np.minimum(np.maximum.accumulate(e), np.maximum.accumulate(e[::-1])[::-1]) - e).max()) < most
def closing(h):
    """how long the mouth may be closed within a word (muttaqiin, tatafakkaruun), in frames: longer in a slow reading"""
    p = pace_of(h); return 18 if p <= 1.1 else 32 if p <= 1.35 else 48
def after(h, o, t):
    """how many letters of a word were written after a moment"""
    X = h.X; return int(((X.wi == o.w) & (X.t >= o.t - .01) & (X.t <= o.te + .01) & (X.t > t)).sum())
def end_of(h, o):
    """the end of the voice in the last word before a pause; when three letters or more come after a silence, that was only a closed letter within the word"""
    te = voice_end(h.ds, o.t, o.te, closing(h)); return o.te if te < o.te - .1 and after(h, o, te + .2) >= 3 else te
def mend(h, out):
    """what the listener writes around a silence between two ayahs: the last letters late, the first letters early, and sometimes the first words twice (once into the silence, where nobody speaks)"""
    W, dv = h.W, h.ds; res = []; i = 0
    while i < len(out):
        o = out[i]; res.append(o); j = i + 1; i += 1
        if j < len(out) and W[out[j].w][:2] != W[o.w][:2] and W[out[j].w][0] == W[o.w][0] and out[j].w > o.w:
            m = j + 1
            while m < len(out) and m - j < 3 and out[m].w > out[m - 1].w: m += 1
            m = next((q for q in range(j + 1, min(m + 1, len(out))) if out[q].w == out[j].w), None)
            r = hush(dv, o.te - .1, out[m].t) if m and out[m].good >= .6 * out[m].n and not hush(dv, o.te - .1, out[j].t) else None
            if r and held(h, o.te + .04, r[0] - .06): i = m
    out = res
    for k, o in enumerate(out):
        y = out[k + 1] if k + 1 < len(out) else None; edge = y is not None and W[y.w][:2] != W[o.w][:2]
        if y is None or edge and RULES[h.rec]["n"] or y.t - o.te >= .25: o.te = end_of(h, o)      # (in the very fast reading the closing of a t is as quiet as a stop)
        if edge and W[y.w][0] == W[o.w][0] and (W[y.w][:2] not in MUQ or W[y.w][2]):      # is what was written before a silence, as the first words of the next ayah, only the end of this one that goes on (muuun, eeen)?
            Y = [y]
            while len(Y) < 4 and k + 1 + len(Y) < len(out) and out[k + 1 + len(Y)].w == Y[-1].w + 1 and W[out[k + 1 + len(Y)].w][:2] == W[y.w][:2]: Y.append(out[k + 1 + len(Y)])
            r = hush(dv, o.t + .1, o.te, max(25, closing(h))) if o.te - o.t > 1.0 else None      # its own last letters written behind a silence: they are the first sounds of the next ayah
            if r and r[1] <= o.te + .05 and after(h, o, r[1] - .05) < 3: o.te = r[0] + .04; y.t = r[1] + .12; y.off = max(1, y.off); y.te = max(y.t, y.te)
            r = hush(dv, max(o.te - .1, y.t - .1), max([v.te for v in Y] + ([out[k + 1 + len(Y)].t] if k + 1 + len(Y) < len(out) else []))); B = [v for v in Y if r and v.t < r[1] - .05]
            if B and not any(v.good >= .75 * v.n and v.n >= 3 and v.te < r[0] + .3 for v in B) and len(B) < len(WORDS[W[y.w][0] - 1][W[y.w][1] - 1]) and not (r[0] > y.t + .15 and hush(dv, o.te, y.t)):      # (not when a silence lies before them, too: then they are what they seem, words with a stop or a closed letter after them)
                X = h.X; m = (X.t >= y.t - .02) & (X.t <= r[0] + .1) & (X.wi >= B[0].w) & (X.wi <= B[-1].w); at = X.at[m]; g_ = int(X.good[m].sum())
                if len(at) and g_ < (.7 if held(h, o.te + .04, r[0] - .06) else .5) * sum(v.n for v in B) and r[1] + .1 < (Y[len(B)].t if len(B) < len(Y) else r[1] + 9):
                    nx_ = Y[len(B)].t if len(B) < len(Y) else max(r[1] + .3 * (len(B) + 1), B[-1].te); o.te = max(o.te, r[0] + .04)
                    for q_, v in enumerate(B): v.t = min(r[1] + .12, nx_ - .05) if q_ == 0 else max(B[q_ - 1].t + .05, r[1] + .12 + (nx_ - r[1] - .12) * q_ / len(B)); v.te = max(v.te, v.t); v.good = min(v.good, max(0, v.n // 2)); v.off = max(1, v.off)
        if edge and W[y.w][0] == W[o.w][0]:                    # the last sound of an ayah can be taken for the first letter of the next (rahiim | maa): then a silence lies between that and the rest of the word
            z = out[k + 2].t if k + 2 < len(out) else y.te + .5; nt = y.te if y.te > y.t + .04 else z; r = hush(dv, y.t, nt) if nt - y.t > .3 else None
            if r and r[1] + .1 < z and not hush(dv, o.te, y.t) and held(h, y.t, r[0] - .06) and (W[y.w][:2] not in MUQ or W[y.w][2]) and (y.te >= r[1] or y.t >= r[0] - .1 or y.good < y.n and r[0] - y.t < .5):
                if r[0] > y.t + .04: o.te = max(o.te, r[0] + .04)
                y.t = r[1] + .12; y.off = max(1, y.off); y.te = max(y.te, y.t)
    return out
def occs(h):
    """word after word in the order of reading, without the bits that are no real reading (a letter or two that only happen to fit)"""
    O = [Occ(r, i) for i, p in enumerate(h.X.passes()) for r in p]
    out = []; i = 0
    while i < len(O):                                          # every pass by itself: does it fit at all?
        j = i
        while j < len(O) and O[j].p == O[i].p: j += 1
        x, y = i, j                                            # a word at its edge that hardly fits is a sound that was taken for it
        while x < y - 1 and O[x].good <= .5 * O[x].n: x += 1
        while x < y - 1 and O[y - 1].good <= .5 * O[y - 1].n: y -= 1
        g = sum(o.good for o in O[x:y]); n = sum(o.n for o in O[x:y])
        if g >= 3 and g >= .5 * n or j - i == len(O): out += O[x:y]
        i = j
    out = mend(h, out)
    # the basmala is read once: of all that looks like it (the seeking of refuge before it does: "... from Satan, the outcast") the reading that fits best, and not after the first ayah
    B = collections.defaultdict(list); first = {}
    for k, o in enumerate(out):
        q = h.W[o.w]
        if q[1] == 0:
            L = B[q[0]]
            if L and L[-1][-1] == k - 1 and out[k - 1].w < o.w: L[-1].append(k)
            else: L.append([k])
        elif letters(q) and o.good >= .5 * o.n: first.setdefault(q[0], []).append(k)
    gone = set()
    for s_, L in B.items():
        f = first.get(s_); lim = f[min(1, len(f) - 1)] if f else 10 ** 9; ok = [r for r in L if r[0] < lim] or L[:1]
        best = max(ok, key=lambda r: (sum(out[k].good for k in r), r[0])); gone |= {k for r in L if r is not best for k in r}
    res = [o for k, o in enumerate(out) if k not in gone]
    return res
def stops(h, O):
    """marks where a phrase ends (o.ph counts phrases); returns what was measured between the words that follow each other"""
    W = h.W; ph = 0; M = [None]; RULE = RULES[h.rec]
    for x, y in zip(O, O[1:]):
        nxt = y.w == x.w + 1 or (y.w > x.w and all(not letters(W[k]) for k in range(x.w + 1, y.w))); gap = y.t - x.te
        q = quiet(h.dv, int(x.te / .02), int(y.t / .02) + 1) if gap >= .1 else [(0, int(x.te / .02))] * 4; d = q[RULE["n"]][0]
        hard = any(x.te - .06 <= c <= y.t + .06 for c in h.cut[max(0, np.searchsorted(h.cut, x.te) - 1):np.searchsorted(h.cut, y.t) + 1])
        edge = W[x.w][:2] != W[y.w][:2]
        over = not nxt and y.w > x.w and W[y.w][0] == W[x.w][0] and W[y.w][1] == W[x.w][1] + 1 and W[y.w][2] <= 2 and not any(letters(W[k]) for k in range(x.w + 1, len(W)) if W[k][:2] == W[x.w][:2]) and W[x.w][1] >= 1      # only the first words of the next ayah were not made out
        if over: s = stopped(h, x, y, q) > 0
        elif not nxt or W[x.w][0] != W[y.w][0]: s = True       # he goes back, or leaves something out; and a surah always ends here
        elif edge: s = stopped(h, x, y, q) > 0
        else: s = d >= RULE["mid"] and (hard and gap >= .3 or gap >= .7 or RULE["n"] == 0 and gap >= .2)
        if s: ph += 1
        y.ph = ph; M.append((gap, d, q, hard, s, edge, nxt))
    return M
def struct(h, verbose=False):
    W = h.W; O = occs(h)
    if not O: return O, [], []
    M = stops(h, O); P = collections.defaultdict(list)
    for o in O: P[o.ph].append(o)
    P = [P[k] for k in sorted(P)]
    A = []; rng = {}                                           # the ayahs of the file (0: basmala) and the words that can be heard of each
    for i, q in enumerate(W):
        if not A or A[-1] != q[:2]: A.append(q[:2]); rng[q[:2]] = [i, i]
        rng[q[:2]][1] = i
    has = [bool(letters(q)) for q in W]; ix = {a: i for i, a in enumerate(A)}
    fl = {}
    for a, (i, j) in rng.items(): k = [w for w in range(i, j + 1) if has[w]]; fl[a] = (k[0], k[-1], len(k)) if k else None
    AH = [a for a in A if fl[a]]                               # those with letters
    ph_of = collections.defaultdict(set)
    for i, p in enumerate(P):
        for o in p: ph_of[W[o.w][:2]].add(i)
    INF = 1e9; best = {(0, 0): (0.0, None, None)}; order = [(0, 0)]; res = None
    both = [sorted(ph_of[AH[m]] & ph_of[AH[m + 1]]) for m in range(len(AH) - 1)] + [[]]      # phrases that go over from one ayah to the next
    # state: (number of ayahs done, first phrase that is free)
    layers = [dict() for _ in range(len(AH) + 1)]; layers[0][0] = (0.0, None)
    head = [W[p[0].w][1] == 0 or bool(fl.get(W[p[0].w][:2])) and p[0].w == fl[W[p[0].w][:2]][0] for p in P]; tail = [W[p[-1].w][1] == 0 or bool(fl.get(W[p[-1].w][:2])) and p[-1].w == fl[W[p[-1].w][:2]][1] for p in P]
    few = np.cumsum([0.0] + [.1 + .05 * len(p) for p in P]); much = np.cumsum([0.0] + [3.0 if len(p) >= 3 or sum(len(letters(W[o.w])) for o in p) >= 8 else .5 + .05 * len(p) for p in P])
    def drop(p, q):
        """what it costs to leave phrases out: little when whole ayahs were read once more, much when they are a part of the reading"""
        if q <= p: return 0.0
        return float(few[q] - few[p]) if head[p] and tail[q - 1] else float(much[q] - much[p])
    for i in range(len(AH)):
        L = layers[i]
        if not L: continue
        a = AH[i]; f, l, n = fl[a]
        # leave this ayah out
        for j, (c, _) in L.items():
            v = c + (3 if a[1] == 0 else 14 + 1.0 * n)
            if v < layers[i + 1].get(j, (INF,))[0]: layers[i + 1][j] = (v, (i, j, None))
        for p in sorted(ph_of[a]):
            js = [(c + drop(j, p), j) for j, (c, _) in L.items() if j <= p]
            if not js: continue
            c0, j0 = min(js); first = P[p][0].w; un = 0 if first == f else (min(6, 1.5 * (first - f)) if f < first <= l else 6)     # does the phrase begin with the ayah? A first word that was not heard is no other beginning
            seen = set(); some = set(); foreign = 0; lastq = p
            for q in range(p, min(len(P), p + 60)):
                k = W[P[q][-1].w][:2]
                for o in P[q]: seen.add(o.w); some.add(W[o.w][:2])
                if k not in fl or k < a or k[0] != a[0]:
                    continue
                e = AH.index(k) if k not in ix2 else ix2[k]
                if e < i: continue
                if e - i > 40: break
                lo, hi = fl[a][0], fl[k][1]; tot = sum(fl[AH[m]][2] for m in range(i, e + 1)); inside = sum(1 for w in seen if lo <= w <= hi and has[w]); foreign = sum(1 for r in range(p, q + 1) for o in P[r] if not lo <= o.w <= hi)
                lw = P[q][-1].w; ue = 0 if lw == hi else min(6, 1.5 * (hi - lw))
                if a[1] == 0:                                  # the basmala: its end is not always made out; it is joined with the first ayah only when both are in one phrase
                    if e == i: ue = min(ue, .5)
                    elif not any({0, 1} <= {W[o.w][1] for o in P[r] if W[o.w][0] == a[0]} for r in range(p, q + 1)): ue += 8
                cross = sum(1 for m in range(i, e) if not any(p <= r <= q for r in both[m]))      # he stopped between them: they are two pieces, even if the first words after the stop were not made out
                v = c0 + un + ue + 4 * foreign + 3 * (tot - inside) + 2.5 * (e - i) + 6 * cross + 20 * sum(1 for m in range(i, e + 1) if AH[m] not in some)      # an ayah of which nothing was heard is no part of it
                if v < layers[e + 1].get(q + 1, (INF,))[0]: layers[e + 1][q + 1] = (v, (i, j0, (p, q)))
                if tot - inside == 0 and q > p + 25: break
    end = min(((c + drop(j, len(P)), j) for j, (c, _) in layers[-1].items()), default=None)
    if end is None: return O, P, None
    U = []; i, j = len(AH), end[1]
    while i > 0:
        c, (pi, pj, pq) = layers[i][j]; U.append((AH[pi:i], pq)); i, j = pi, pj
    return O, P, U[::-1]
ix2 = {}
def run(h):
    global ix2
    A = []
    for q in h.W:
        if (not A or A[-1] != q[:2]): A.append(q[:2])
    AH = [a for a in A if any(letters(q) for q in ((a[0], a[1], i) for i in range(4 if a[1] == 0 else len(WORDS[a[0] - 1][a[1] - 1]))))]
    ix2 = {a: i for i, a in enumerate(AH)}; return struct(h)
if __name__ == "__main__":
    import time
    rec = sys.argv[1]; only = [int(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else None; D = data(rec); F = files(D); t0 = time.time(); J = []; miss = []; drops = []; n = 0
    for k, (u, d, ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or only and ay[0][0] not in only: continue
        h = Heard(rec, k, ay); O, PH, U = run(h); used = set()
        if U is None: print("no way", k, ay[0]); continue
        for A, pq in U:
            n += len(A)
            if pq is None: miss += [a for a in A if a[1]]; continue
            used |= set(range(pq[0], pq[1] + 1))
            if len(A) > 1: J.append((A[0], A[-1]))
        for i, p in enumerate(PH):
            if i not in used: drops.append((h.W[p[0].w], h.W[p[-1].w], round(p[0].t, 1)))
    print(rec, "ayahs", n, "joined", len(J), "ayahs in them", sum(b[1] - a[1] + 1 for a, b in J), "missing", len(miss), miss[:12], "phrases not used", len(drops), round(time.time() - t0), "s")
    print("  joined:", " ".join(f"{a[0]}:{a[1]}-{b[1]}" for a, b in J)[:1500]); print("  not used:", drops[:25])
