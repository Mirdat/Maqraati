"""Writes the new cuts, word times, repeats and joined ayahs of a recording."""
import sys;sys.path.insert(0,"/tmp/rl")
from build import *
def dips(snd, t0, t1, need=8.5, L=10, span=100):
    """the stops between two moments: [(moment the sound has gone, quietest, voice begins again, how deep)]"""
    dv = snd.h.dv; i0, i1 = int(t0 / FR), int(t1 / FR); out = []
    if i1 - i0 < 6: return out
    lo = max(0, i0 - span); e = dv[lo:min(len(dv), i1 + span)].astype(float); from numpy.lib.stride_tricks import sliding_window_view as sw
    q = sw(np.pad(e, (L // 2, L - 1 - L // 2), constant_values=200), L).max(1); P_ = np.pad(e, (span, span), constant_values=-1); d = np.minimum(sw(P_, span + 1)[:len(e)].max(1), sw(P_, span + 1)[span:span + len(e)].max(1)) - q
    c = [i for i in range(i0 - lo, i1 - lo) if d[i] >= need and q[i] <= q[max(0, i - 15):i + 16].min() + 1e-9]
    g = []
    for i in c:
        if g and i - g[-1][-1] <= 15: g[-1].append(i)
        else: g.append([i])
    for x in g:                                                # the voice around the quiet place
        a, z = x[0], x[-1]; b = q[a]; th = b + max(3.0, .4 * d[a]); 
        while a > 0 and e[a - 1] < th: a -= 1
        while z < len(e) - 1 and e[z + 1] < th: z += 1
        if (z - a) * FR >= .016 * L and not (out and (lo + a) * FR < out[-1][2] - .01): out.append(((lo + a) * FR, (lo + (x[0] + x[-1]) // 2) * FR, (lo + z + 1) * FR, float(d[x[0]])))      # a long silence is one stop
    return out
_KD = {}
def kind(q):
    """how a word begins, as far as it matters for the moment at which its first letter is written: a held or doubled first letter comes late"""
    s, a, i = q
    if (s, a) not in _KD:
        W_ = [w for w in ST._U[s - 1][a - 1].split() if any(map(ST._B, w))]; K = []
        for w in W_:
            L = []
            for c in w:
                if ST._B(c): L.append([c, ""])
                elif L: L[-1][1] += c
            sh = ["\u0651" in m for _, m in L]
            if L[0][0] == "\u0671": K.append(("an" if L[2][0] == "ن" else "all" if L[2][0] == "ل" else "as") if len(L) > 2 and L[1][0] == "ل" and sh[2] else "all" if len(L) > 1 and sh[1] and L[1][0] == "ل" else "at" if len(L) > 1 and sh[1] else "al")
            elif sh[0]: K.append("m" if L[0][0] == "م" else "n" if L[0][0] == "ن" else "sh")
            elif len(L) > 1 and sh[1] and L[1][0] in "نم": K.append("inn")
            elif L[0][0] in "أإءآ": K.append("a")
            else: K.append("")
        _KD[(s, a)] = K if len(K) == len(WORDS[s - 1][a - 1]) else [""] * len(WORDS[s - 1][a - 1])
    return _KD[(s, a)][i]
# how long after the beginning of the word its first letter is written, by the time since the last letter of the word before (< .3, .5, .8, more); measured with recordings whose word times are known
LAG = {"": (.06, .08, .10, .12), "a": (.10, .10, .12, .14), "al": (.16, .20, .30, .34), "all": (.22, .25, .30, .30), "as": (.18, .23, .33, None), "at": (.16, .18, .26, .35), "m": (.08, .10, .10, .16), "n": (.04, .04, .04, .08), "sh": (.08, .08, .09, .12), "inn": (.12, .10, .10, .18), "an": (.20, .40, None, None)}
def short_end(q):
    """does the word end in a short vowel (as it is written, with the next one read on)?"""
    s, a, i = q; W_ = [w for w in ST._U[s - 1][a - 1].split() if any(map(ST._B, w))]
    if len(W_) != len(WORDS[s - 1][a - 1]): return True
    return W_[i].rstrip("\u06d6\u06d7\u06d8\u06da\u06db\u06dc\u06de\u06e2\u06ed\u06e9")[-1:] in ("\u064e", "\u064f", "\u0650")
def begins(q, t, te, prev=None):
    """the beginning of a word inside a phrase. t: the moment of its first letter, te: of the last letter of the word before (or None)"""
    if q[1] == 0: return t - .2
    k = kind(q); g = 9.0 if te is None else t - te
    if te is None: return t - (LAG[k][1] or .4)
    if g >= .5 and prev is not None and prev[1]:
        sh = short_end(prev)
        if k in ("as", "an", "all", "at") and not sh: return te + (.04 if g < .7 else .06 if g < .9 else .16)      # fi s-samaa: the long vowel before it is short, and the s is held
        if k == "inn" and sh and g >= .9: return te + .45
    b = 0 if g < .3 else 1 if g < .5 else 2 if g < .8 else 3; l = LAG[k][b]
    return t - l if l is not None else te + (.36 if k == "as" else .03 if g < .8 else .16)
EA_ID = dict(husary="Husary_128kbps", husary_mjw="Husary_128kbps_Mujawwad", husary_mlm="Husary_Muallim_128kbps", minshawi="Minshawy_Murattal_128kbps", minshawi_mjw="Minshawy_Mujawwad_192kbps", basit="Abdul_Basit_Murattal_192kbps", basit_mjw="Abdul_Basit_Mujawwad_128kbps", banna="mahmoud_ali_al_banna_32kbps", naina="Ahmed_Neana_128kbps", tunaiji="khalefa_al_tunaiji_64kbps", afasy="Alafasy_128kbps", sudais="Abdurrahmaan_As-Sudais_192kbps", shuraim="Saood_ash-Shuraym_128kbps", maher="Maher_AlMuaiqly_64kbps", ghamdi="Ghamadi_40kbps", dosari="Yasser_Ad-Dussary_128kbps", shatri="Abu_Bakr_Ash-Shaatree_128kbps", hudhaifi="Hudhaify_128kbps", ayyub_mrt="Muhammad_Ayyoub_128kbps")
ABSENT = {"khalid_ghamdi": {(2, 92), (2, 93), (76, 28)} | {(2, a) for a in range(135, 142)}, "yasser_juz": {(38, 66), (38, 67)}}      # really not in the recording, or not whole
OTHER = []
def known_times(EA, W, OC, on0, same, stat, near, dev):
    G = collections.defaultdict(dict)
    for i, o in enumerate(OC):
        q = W[o.w]
        if q[1] and o.good >= .6 * o.n and q[2] not in G[q[:2]]: G[q[:2]][q[2]] = (min(max(on0, o.t - .5), o.t - .02) if i == 0 else begins(q, o.t, OC[i - 1].te if o.p == OC[i - 1].p and o.w == OC[i - 1].w + 1 else None, W[OC[i - 1].w]))
    for (s_, a_), g_ in G.items():
        x_ = (EA.get(str(s_)) or [None] * 300)[a_ - 1]
        if not x_: continue
        m_ = collections.defaultdict(list)
        for t_, i_ in (x_ if isinstance(x_[0], list) else [[t_, i_] for i_, t_ in enumerate(x_)]):
            if i_ >= 0: m_[i_].append(t_)
        df = np.array([t_ - m_[i_][0] for i_, t_ in g_.items() if i_ in m_])
        if len(df) >= 4 and len(m_) == len(WORDS[s_ - 1][a_ - 1]): dev.append(float(np.median(np.abs(df - np.median(df)))))
        if len(df) >= 3 and len(m_) == len(WORDS[s_ - 1][a_ - 1]) and np.percentile(np.abs(df - np.median(df)), 60) < .25: near[(s_, a_)] = {i_: [t_ + float(np.median(df)) for t_ in v_] for i_, v_ in m_.items()}
        if len(df) >= 3 and len(m_) == len(WORDS[s_ - 1][a_ - 1]) and np.percentile(np.abs(df - np.median(df)), 75) < .15:
            b_ = float(np.median(df)); same[(s_, a_)] = {i_: [t_ + b_ for t_ in v_] for i_, v_ in m_.items()}; stat["same reading"] += 1
def mine(h, x, q, t0, t1):
    """do the letters heard between these moments fit the beginning of this ayah at least as well as the end of the one before?"""
    if not x: return True
    f0, f1 = fits(h, x["A"][-1], q, t0 - .1, t1 + .1); return f1 >= f0
def repair(snd, items, same, stat, LOG):
    """a beginning or an end that was cut off, as the known word times show"""
    e = snd.e; n = len(e)
    for k, (y, A, pre) in enumerate(items):
        if not A: continue
        x = items[k - 1][0] if k else None; z = items[k + 1][0] if k + 1 < len(items) else None
        m = same.get(A[0])
        if m and not pre and y["st"] > m[0][0] + .12 and mine(snd.h, x, A[0], m[0][0], y["st"]):
            t0 = m[0][0]; i = int(t0 / FR); c = int(y["st"] / FR); lv = np.percentile(e[c:min(n, c + 300)], 75); v = e[i + 3:int(min(y["st"], t0 + 1.0) / FR)]
            lo = max(0, int((t0 - .8) / FR), int((x["te"] + .02) / FR) if x and x["te"] < t0 - .1 else 0); w = e[lo:i + 6]
            if len(v) >= 3 and (v > lv - 22).mean() >= .6 and len(w) > 3:
                mn = w.min(); j = lo + int(np.nonzero(w <= mn + 1)[0][-1]); th = mn + max(4.0, .4 * (lv - mn))
                if mn <= lv - 12:
                    o = j
                    while o < n - 1 and e[o] < th: o += 1
                    a = o
                    while a > lo and e[a - 1] < th and (o - a) * FR < LEADIN: a -= 1
                    st = max(a * FR, 0.0); LOG.append(("beginning by the known times", A[0], round(y["st"], 2), round(st, 2))); stat["beginnings repaired"] += 1
                    y["st"] = min(st, o * FR - .04); y["on"] = (y["on"][0], j * FR, o * FR)
                    if x and x["en"] > y["st"]: x["en"] = max(y["st"], x["st"] + .3); x["st"], x["en"] = snd.trim(x["st"], x["en"], x["on"][2], min(x["te"], x["en"] - .1))
                elif y["st"] > t0 + .3:                        # he read on over the border, after a part that he had said once more
                    j = int((t0 - .3) / FR); w = e[j:i + 5]; o = j + int(np.argmin(w)); st = o * FR; LOG.append(("beginning by the known times (joined)", A[0], round(y["st"], 2), round(st, 2))); stat["beginnings repaired"] += 1
                    y["st"] = st; y["on"] = (y["on"][0], st, st + .02)
                    if x and x["en"] > y["st"]: x["en"] = max(y["st"], x["st"] + .3); x["st"], x["en"] = snd.trim(x["st"], x["en"], x["on"][2], min(x["te"], x["en"] - .1))
        m = same.get(A[-1])
        if m:
            t1 = [t for t in m[max(m)] if t < (z["st"] - .2 if z else 1e9)]; pv = m[max(m) - 1][0] if max(m) else y["st"]
            t1 = [t for t in t1 if t > pv]
            if t1 and y["en"] < t1[0] + .25 and all(len(v) == 1 for v in m.values()):
                i = int(t1[0] / FR); lv = np.percentile(e[max(0, i - 300):min(n, i + 50)], 75); v = e[i + 3:i + 20]
                if len(v) > 5 and (v > lv - 22).mean() >= .6:
                    gone, other = snd.ends(t1[0] + .3, z["st"] if z else None); en = min(gone + .8, z["st"] if z else snd.h.meta["dur"])
                    if en > y["en"] + .1: LOG.append(("end by the known times", A[-1], round(y["en"], 2), round(en, 2))); stat["ends repaired"] += 1; y["en"] = en; y["te"] = max(y["te"], min(gone, en) - .1)
def r2(x): return round(float(x), 2)
OPEN = {("qarafi", 22): (0.0, {0: .2}), ("qarafi", 37): (0.0, {0: .5}), ("qarafi", 63): (0.0, {0: .1, 1: .8, 2: 5.15}), ("qarafi", 66): (0.0, {0: .3}), ("qarafi", 70): (0.0, {0: .1, 1: 1.05, 2: 6.8}), ("qarafi", 75): (0.0, {0: .1}), ("bandar_haram", 108): (.3, {0: .4}), ("banna", 37): (.36, {0: .44})}
def opening_of_fatiha(rec, h, snd, e, JN):
    """the seeking of refuge before the first basmala is no part of the first ayah: the piece begins with the basmala that he reads last"""
    if rec in ("husary_mjw", "basit_mjw"):
        g, w = ([9.0, e["segs"][0][1]], [9.1, 11.45, 12.15, 13.3]) if rec == "husary_mjw" else ([7.35, e["segs"][0][1]], [7.6, 9.5, 10.1, 11.3]); e["segs"][0] = g; e["w"][0] = w
        if e.get("r"): e["r"][0] = None
        return "by hand"
    if rec == "ranjdar": e["segs"][0][0] = 2.27; e["w"][0] = [2.32, 2.65, 2.92, 3.41]; return "by hand"
    g = e["segs"][0]; J = next((j for j in JN if j[0] == 1), None); lim = e["w"][1][0] - .6; H = []; S = {}
    for n in "ab":
        T, K = h.raw[n][:2]; c = [(float(t), V[int(k)]) for t, k in zip(T, K) if t < lim + .6 and RED[k]]; S[n] = c
        for i in range(1, len(c) - 1):
            if c[i][1] == "س" and c[i + 1][1] == "م" and c[i + 1][0] - c[i][0] < 1.2: H.append(c[i - 1][0] if c[i - 1][1] == "ب" and c[i][0] - c[i - 1][0] < .6 else c[i][0] - .1)
    H = [t for t in H if t < lim - .3]
    if not H: return None
    c0 = max(H); c0 = min(t for t in H if t > c0 - .6)
    if c0 - g[0] < 1.0: return None
    x = snd.e; i0, i1 = int((c0 - .8) / FR), int((c0 + .02) / FR); w = x[i0:i1 + 1]; hi = np.percentile(x[i1:i1 + 150], 75); mn = w.min(); j = int(np.nonzero(w <= mn + 1.5)[0][-1]); th = mn + max(3.0, .35 * (hi - mn)); o = j
    while o < len(w) - 1 and w[o] < th: o += 1
    a = o
    while a > 0 and w[a - 1] < th and (o - a) * FR < LEADIN: a -= 1
    st, on = (i0 + min(a, j)) * FR if (o - a) * FR < LEADIN else (i0 + a) * FR, (i0 + o) * FR; W_ = [None] * 4; W_[0] = on
    for n in "ab":                                             # allaahi, ar-rahmaani, ar-rahiim: by their letters
        c = [v for v in S[n] if v[0] >= c0 - .05]; t = "".join(v[1] for v in c); k = t.find("م"); r1 = t.find("ر"); r2_ = t.find("ر", r1 + 1)
        if k < 0 or r1 < 0 or r2_ < 0 or k > 3: continue
        L1 = next((q for q in range(k + 1, r1) if t[q] in "لٱ"), None); f = lambda r: next((q for q in range(max(k + 1, r - 2), r) if t[q] in "لٱ"), r)
        if L1 is None: continue
        for z, q in ((1, L1), (2, f(r1)), (3, f(r2_))):
            if W_[z] is None: W_[z] = c[q][0] - min(.16, .5 * (c[q][0] - c[q - 1][0]))
    E = J[2] if J and len(J) > 2 else (e.get("r") or [None])[0] or []; k0 = max([i for i, (t, i_) in enumerate(E) if i_ == 0 and t > c0 - .7], default=None)
    if k0 is not None:                                         # the last pass, as it was made out
        P = {i_: t for t, i_ in E[k0:] if 0 <= i_ < 4 and t < lim}
        if set(P) == {0, 1, 2, 3} and P[0] < P[1] < P[2] < P[3]: W_ = [on, P[1], P[2], P[3]]
    if None in W_ or not W_[0] < W_[1] < W_[2] < W_[3] < lim: return ("words of the basmala not clear", W_)
    e["segs"][0] = [r2(st), g[1]]; e["w"][0] = [r2(max(t, st + .02)) for t in W_]
    if e.get("r"): e["r"][0] = None
    if J and len(J) > 2: J[2] = [[t, i] for t, i in zip(e["w"][0], range(4))] + [[t, i] for t, i in E if t >= lim]
    return ("the piece begins with the basmala", g[0], r2(st), e["w"][0])
def make(rec, only=None):
    EA = None; same = {}
    if rec in SRC and rec in EA_ID: EA = json.load(open(R0 + f"data/w/ea_{EA_ID[rec]}.json"))
    D, N, F, HH, OFF, LOG = build(rec, only); stat = collections.Counter(); diff = []; JN = collections.defaultdict(list); done = set()
    for k, v in HH.items():
        u, dur, ay = F[k]
        if len(v) < 3: continue
        h, (O, PH, U), Y, snd, _ = v; W = h.W; pos0 = {}
        for i, q in enumerate(W): pos0.setdefault(q[:2], i)
        old = {}
        def olds(s, a):
            if (s, a) in same: return same[(s, a)]
            if (s, a) not in old:
                e = D[str(s)]; w = e["w"][a - 1]; r = (e.get("r") or [None] * 999)[a - 1]; m = collections.defaultdict(list)
                for t, i in (r or [[t, i] for i, t in enumerate(w or [])]):
                    if i >= 0: m[i].append(t)
                old[(s, a)] = m
            return old[(s, a)]
        items = [(y, [a for a in y["A"] if a[1]], y["A"][0][1] == 0 and len(y["A"]) > 1) for y in Y]
        if EA:                                                 # is it the same reading as the one that the app had ayah by ayah? Then its word times are known
            near = {}; dev = []
            for y, A, pre in items:
                if A: known_times(EA, W, [o for p in range(y["p"], y["q"] + 1) for o in PH[p]], y["on"][2], same, stat, near, dev)
            pc_ = max(1.0, getattr(h, "pace", 1.0)); own = len(dev) >= 2 and np.median(dev) <= .062 * pc_ and np.percentile(dev, 80) <= .16 * pc_
            if not own:                                        # another reading, that is only like it here and there
                for _, A, pre in items:
                    for a in A: same.pop(a, None)
                stat["files with another reading"] += 1; OTHER.append((ay[0][0], len(dev), round(float(np.median(dev)), 3) if dev else None))
            else: repair(snd, items, near, stat, LOG)
        for n, (y, A, pre) in enumerate(items):
            if not A: continue
            s = A[0][0]; e, eo = N[str(s)], D[str(s)]; nx = items[n + 1][0] if n + 1 < len(items) else None
            en, st0, on0 = y["en"], y["st"], y["on"][2]
            # --- the words in the order of reading
            OC = [o for p in range(y["p"], y["q"] + 1) for o in PH[p]]; ev = []; lastph = None
            fill = []                                          # places in ev whose word was not (well) heard, though the reading went on over it
            for i, o in enumerate(OC):
                q = W[o.w]; newph = o.ph != lastph; lastph = o.ph
                if i and o.p == OC[i - 1].p and o.w > OC[i - 1].w + 1:
                    for w in range(OC[i - 1].w + 1, o.w): fill.append(len(ev)); ev.append([None, w])
                if o.good < (o.n if o.n <= 2 else .6 * o.n) and not newph:      # hardly heard: its place is worked out from its neighbours and the present data
                    stat["poorly heard"] += 1; fill.append(len(ev)); ev.append([None, o.w]); continue
                if newph: b = on0 if i == 0 else snd.pause(OC[i - 1].te, o.t, q, o.off)[2]; t = min(max(b, o.t - .5), o.t - .02)
                else: t = begins(q, o.t, OC[i - 1].te if i and o.p == OC[i - 1].p and o.w == OC[i - 1].w + 1 else None, W[OC[i - 1].w] if i else None)
                if o.off > 0: t -= .05 * min(o.off, 5)
                if q[1] and q[0] == s and (eo["segs"][q[1] - 1] or (s, q[1]) in same):
                    # the present time stays when it fits the letters: after those of the word before, not after the first of this one (a long nasal sound at the start of a word is written late)
                    m = [x for x in olds(s, q[1]).get(q[2], []) if abs(x - t) <= (.16 if newph else .3) or not newph and OC[i - 1].te - .35 <= x <= o.t + .1 and t - x < 2.5]
                    if m: t = min(m, key=lambda x: abs(x - t))
                ev.append([t, o.w])
            known = [i for i, x in enumerate(ev) if x[0] is not None]
            for i in fill:
                i1 = max((k for k in known if k < i), default=None); i2 = min((k for k in known if k > i), default=None); t1 = ev[i1][0] if i1 is not None else on0; t2 = ev[i2][0] if i2 is not None else min(en, OC[-1].te + .3)
                i1 = i1 if i1 is not None else -1; i2 = i2 if i2 is not None else len(ev); z = [len(letters(W[ev[k][1]])) + 1 for k in range(max(0, i1), i2)]; g = t1 + (t2 - t1) * sum(z[:i - max(0, i1)]) / max(1, sum(z)); q = W[ev[i][1]]
                m = [x for x in (olds(s, q[1]).get(q[2], []) if q[1] and q[0] == s and (eo["segs"][q[1] - 1] or (s, q[1]) in same) else []) if max(t1, ev[i - 1][0] if i and ev[i - 1][0] is not None else t1) + .03 < x < t2 - .03]
                ev[i][0] = min(m, key=lambda x: abs(x - g)) if m else g
            # where the voice goes on but no word was made out, the present data may know what was said: words he went on with before he stopped and went back, or said once more
            last = {}
            for o in OC: last.setdefault(o.w, []).append(o.te)
            j = 1
            while j < len(ev):
                (t1, w1), (t2, w2) = ev[j - 1], ev[j]; q = W[w2]; he = t2; hs = max([x for x in last.get(w1, []) if t1 - .1 <= x <= t2 + .3], default=t1 + .3)
                if q[1] and q[0] == s and W[w1][:2] == q[:2] and eo["segs"][q[1] - 1] and he + OFF - hs >= .85:
                    ol = olds(s, q[1]); X = sorted((x, i) for i, L_ in ol.items() for x in L_ if hs - .4 < x < he - .25 and x > t1 + .15); k = [i for _, i in X]; i1, i2 = W[w1][2], q[2]
                    up = bool(k) and all(b_ == a_ + 1 for a_, b_ in zip(k, k[1:])); used = {x for x, _ in X}; near = lambda i, t: any(abs(x - t) < .5 and x not in used for x in ol.get(i, []))
                    if up and near(i1, t1) and near(i2, t2) and (k[0] == i1 + 1 and i2 <= k[-1] or k[0] == i2 and i1 + 1 == i2 or k[-1] + 1 == i2 and k[0] <= i1):
                        v = h.dv[int(X[0][0] * 50):int(min(he - .1, X[-1][0] + .4) * 50) + 1]
                        if len(v) and (v >= np.percentile(h.dv[max(0, int((t2 - 5) * 50)):int((t2 + 5) * 50)], 75) - 13).mean() > .5:
                            for n_, (x, i) in enumerate(X): ev.insert(j + n_, [x, pos0[(s, q[1])] + i])
                            stat["repeats from the present data"] += 1; j += len(X)
                j += 1
            ev[0][0] = max(ev[0][0], st0 + .02)
            for i in range(1, len(ev)): ev[i][0] = max(ev[i][0], ev[i - 1][0] + .04)
            cur, ce, cs, cn = A, ev, st0, en
            lo = pos0[cur[0]]; nw = [len(WORDS[s - 1][a - 1]) for _, a in cur]; tot = sum(nw)
            E = [[t, w - lo if lo <= w < lo + tot else -1] for t, w in ce]; E = [x for i, x in enumerate(E) if not (x[1] == -1 and i and E[i - 1][1] == -1)]
            # words that were not heard: by the old times, or evenly between their neighbours
            first_t = {}
            for t, w in E:
                if w >= 0: first_t.setdefault(w, t)
            flat = [(s, a, i) for (_, a), m in zip(cur, nw) for i in range(m)]; lost = [w for w in range(tot) if w not in first_t]
            for w in lost:
                a_, i_ = flat[w][1:]; p1 = max((x for x in first_t if x < w), default=None); p2 = min((x for x in first_t if x > w), default=None); t1 = first_t[p1] if p1 is not None else cs
                if p1 is not None: c = [i for i, x in enumerate(E) if x[1] == p1]; at = c[-1] + 1; t1 = E[c[-1]][0]          # the last time that the word before it was read
                else: at = 0
                t2 = E[at][0] if at < len(E) else cn; m = [x for x in (olds(s, a_).get(i_, []) if eo["segs"][a_ - 1] or (s, a_) in same else []) if t1 + .03 < x < t2 - .03]
                if letters(flat[w]): stat["words not heard"] += 1
                if m: t = m[0]
                else:
                    nl = lambda q: len(letters(q)) + 1; j2 = p2 if p2 is not None else w + 1; j1 = p1 if p1 is not None else w
                    z = [nl(flat[x]) for x in range(j1, min(j2, tot))]; t = t1 + (t2 - t1) * sum(z[:w - j1]) / max(1, sum(z)) if sum(z) else (t1 + t2) / 2
                E.insert(at, [t, w]); first_t[w] = t
            for i in range(1, len(E)): E[i][0] = max(E[i][0], E[i - 1][0] + .02)
            if EA and [w for _, w in E] == list(range(tot)):       # read once from beginning to end, as in the known times: then those are the best
                c0 = 0
                for (_, a), m in zip(cur, nw):
                    K = same.get((s, a))
                    if K and all(len(K[i]) == 1 for i in range(m)):
                        T_ = [K[i][0] for i in range(m)]; lo_ = E[c0 - 1][0] if c0 else cs; hi_ = E[c0 + m][0] if c0 + m < tot else cn
                        if all(q > p for p, q in zip(T_, T_[1:])) and T_[-1] < hi_ - .1 and (m == 1 or T_[1] > lo_ + .05):
                            for i in range(m):
                                if i or lo_ + .02 < T_[0] < T_[1] and abs(T_[0] - E[c0][0]) < .6: E[c0 + i][0] = T_[i] if i or not c0 else max(T_[0], lo_ + .02)
                    c0 += m
                for i in range(1, len(E)): E[i][0] = max(E[i][0], E[i - 1][0] + .02)
            E = [[r2(t), w] for t, w in E]; plain = [w for _, w in E] == list(range(tot)); c0 = 0; inner = []
            for (_, a), m in zip(cur, nw):
                inner.append(E[[w for _, w in E].index(c0)][0]); w_ = [next(t for t, w in E if w == c0 + i) for i in range(m)]; e["w"][a - 1] = w_
                if e.get("r"): e["r"][a - 1] = None if len(cur) > 1 or plain else [x for x in E]
                elif not plain and len(cur) == 1: e["r"] = [None] * len(e["segs"]); e["r"][a - 1] = [x for x in E]
                c0 += m
            bd = [r2(cs)] + [r2(x - .02) for x in inner[1:]] + [r2(cn)]
            for j, (_, a) in enumerate(cur): e["segs"][a - 1] = [bd[j], bd[j + 1]]; done.add((s, a))
            if len(cur) > 1: JN[s].append([cur[0][1], cur[-1][1]] + ([] if plain else [E]))
            if pre: stat["with basmala"] += 1; LOG.append(("begins with the basmala", cur[0]))
        LOG += [("odd opening", x) for x in getattr(h, "odd", [])]
        if (1, 1) in ay and (1, 1) in done: LOG.append(("Al-Fatiha", opening_of_fatiha(rec, h, snd, N["1"], JN.get(1, []))))
        if rec == "rajih_khallad" and (9, 1) in ay and (9, 1) in done:      # he reads Al-Anfal and At-Tawbah in one breath: "... ʿaliimum | baraa'ah"
            e = N["9"]; e["segs"][0][0] = 26.6; e["w"][0][0] = 26.64
            if e.get("r") and e["r"][0]: e["r"][0] = [[max(t, 26.64), i] for t, i in e["r"][0]]
        for (rc, s_), (st_, w_) in OPEN.items():               # openings without a basmala whose first syllable is held for seconds (yaaa | ayyuhaa), taken for a basmala by the listener
            if rc == rec and (s_, 1) in ay and (s_, 1) in done:
                e = N[str(s_)]
                if e["segs"][0][0] > st_ + .3:
                    e["segs"][0][0] = st_
                    for i_, t_ in w_.items(): e["w"][0][i_] = t_
                    if e.get("r") and e["r"][0]: LOG.append(("opening with repeats", s_))
        # two short ayahs that the listener left out, by hand
        if rec == "dosari" and (102, 3) in ay and (102, 3) not in done:
            e = N["102"]; e["segs"][1][1] = 6.36; e["segs"][2] = [6.36, 11.3]; e["w"][2] = [6.4, 7.42, 8.04]; e["segs"][3][0] = 11.3; e["w"][3][0] = 11.56; done.add((102, 3))
        if rec == "banna_mjw" and (93, 1) in ay and (93, 1) not in done:
            e = N["93"]; e["segs"][0] = [2.5, 4.55]; e["segs"][1][0] = 4.55; e["w"][0] = [2.62]; e["w"][1][0] = 4.6; done.add((93, 1)); g = next((g for g in JN[93] if g[0] == 2), None)
            if g is None: LOG.append(("93:2 is not joined", 93))
            else:
                g[0] = 1
                if len(g) > 2: E = [[t, i + 1 if i >= 0 else i] for t, i in g[2]]; E[0][0] = 4.6; g[2] = [[2.62, 0]] + E
        # where the mp3 frames lie
        ff = f"/tmp/rl/lab2/{rec}/frames{k}.npz"; at = None
        if os.path.exists(ff): z_ = np.load(ff); at = (z_["t"].astype(float), z_["pos"].astype(np.int64), int(z_["sz"]))
        elif h.meta["nf"] > 20:
            fd = min((1152 / r for r in (44100, 48000, 32000)), key=lambda v: abs(h.meta["nf"] * v - h.meta["dur"]))      # the rate that fits the length: the last header that looked like a frame may be none
            if abs(h.meta["nf"] * fd - h.meta["dur"]) <= max(.5, .0015 * h.meta["dur"]): offs = np.concatenate([[h.meta["o0"]], h.meta["o0"] + np.cumsum(h.dl)]) if len(h.dl) else np.array([h.meta["o0"]]); at = (np.arange(len(offs)) * fd, offs, h.meta["sz"])
            if abs(h.meta["nf"] * 1152 / h.meta["sr"] - h.meta["dur"]) > .5: LOG.append(("other rate", ay[0][0], h.meta["sr"], round(1152 / fd)))
        for s, a in ay:
            e = N[str(s)]
            if e.get("b") and e["segs"][a - 1]:
                g = e["segs"][a - 1]
                if at is None: e["b"][a - 1] = None; LOG.append(("no frames", s)) if a == 1 else None; continue
                t_, o_, size = at; k0 = max(0, min(int(np.searchsorted(t_, g[0], "right")) - 1, len(o_) - 1) - 6); k1 = min(len(o_), int(np.searchsorted(t_, g[1])) + 2); e["b"][a - 1] = [int(o_[k0]), int(o_[k1]) if k1 < len(o_) else int(size), round(float(t_[k0]), 4)]
    for s, e in N.items():
        if not s.isdigit(): continue
        e.pop("jn", None)
        if JN.get(int(s)): e["jn"] = sorted(JN[int(s)])
        if e.get("r") and not any(e["r"]): e.pop("r")
        elif e.get("r"): e["r"] = [x or [] for x in e["r"]]
    for s, a in sorted({q for k in HH for q in F[k][2]} - done):      # an ayah that was not made out keeps its present place, and what lies around it gives way; one that the recording does not have goes
        e = N[str(s)]; g = e["segs"][a - 1]
        if (s, a) in ABSENT.get(rec, ()):
            e["segs"][a - 1] = e["w"][a - 1] = None
            for k_ in ("b", "r"):
                if e.get(k_): e[k_][a - 1] = None
        elif g:
            if a > 1 and (s, a - 1) in done and e["segs"][a - 2][0] < g[0] < e["segs"][a - 2][1]: e["segs"][a - 2][1] = r2(max(g[0], max(e["w"][a - 2]) + .15)); g[0] = max(g[0], e["segs"][a - 2][1])
            if a < len(e["segs"]) and (s, a + 1) in done and e["segs"][a][0] <= g[0] < e["w"][a][0]: e["segs"][a][0] = min(g[1], max(g[0], e["w"][a][0]))
            if a < len(e["segs"]) and (s, a + 1) in done and g[0] < e["segs"][a][0] < g[1]: g[1] = e["segs"][a][0]
    for s, a in ABSENT.get(rec, ()):                           # one that was heard, but not whole
        if (s, a) in done and (not only or s in only):
            e = N[str(s)]; e["segs"][a - 1] = e["w"][a - 1] = None
            for k_ in ("b", "r"):
                if e.get(k_): e[k_][a - 1] = None if k_ == "b" else []
            for g in e.get("jn", []):
                if g[0] <= a <= g[1]: LOG.append(("absent in a joined piece", s, a, g[:2])); g[:] = [g[0], a - 1]
            if "jn" in e: e["jn"] = [g for g in e["jn"] if g[0] < g[1]]
    allay = {(int(s), i + 1) for s, e in D.items() if s.isdigit() for i, g in enumerate(e["segs"]) if g}
    seen = {q for k in HH for q in F[k][2]}
    return D, N, dict(stat=stat, left=sorted((allay & seen) - done), new=sorted(done - allay), LOG=LOG, OFF=OFF, HH=HH, F=F, JN=JN)
def evs(e, a):
    r = (e.get("r") or [None] * 999)[a - 1]; return r or [[t, i] for i, t in enumerate(e["w"][a - 1] or [])]
def compare(D, N, info):
    c = collections.Counter(); ex = collections.defaultdict(list)
    for s, e in N.items():
        if not s.isdigit(): continue
        inj = {a for g in e.get("jn", []) for a in range(g[0], g[1] + 1)}
        for i, g in enumerate(e["segs"]):
            o = D[s]["segs"][i]; a = i + 1
            if g is None or o is None or (int(s), a) not in {q for q in info["seen"]}: continue
            c["ayahs"] += 1; x, y = evs(D[s], a), evs(e, a)
            if a in inj: c["in joined"] += 1
            if a not in inj and [w for _, w in x] != [w for _, w in y]: c["other order of words"] += 1; ex["order"].append((int(s), a, len(x), len(y)))
            wo, wn = D[s]["w"][i] or [], e["w"][i]; far = sum(1 for p, q in zip(wo, wn) if abs(p - q) > .4); c["words"] += len(wn); c["words moved > .4 s"] += far
            if far: c["ayahs with moved words"] += 1; ex["moved"].append((int(s), a, far))
            # does the present cut miss a part? (its start is later than the voice begins, or its end is before the last word)
            if not o: continue
            if o[0] > wn[0] + .05: c["began too late"] += 1; ex["late"].append((int(s), a, round(o[0] - wn[0], 2)))
            if o[0] < g[0] - 1.0: c["began in the ayah before"] += 1; ex["early"].append((int(s), a, round(g[0] - o[0], 2)))
            if o[1] < wn[-1] + .15: c["ended too soon"] += 1; ex["soon"].append((int(s), a, round(wn[-1] - o[1], 2)))
    return c, ex
if __name__ == "__main__":
    rec = sys.argv[1]; only = [int(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 and sys.argv[2] != "all" else None
    D, N, I = make(rec, only); I["seen"] = {q for k in I["HH"] for q in I["F"][k][2]}; c, ex = compare(D, N, I)
    print(rec, "offset", round(I["OFF"], 3), dict(I["stat"]), "joined pieces", sum(len(v) for v in I["JN"].values()), "left as they were", len(I["left"]), I["left"][:10], "new", I["new"][:10], I["LOG"][:8]); print("  ", dict(c))
    for k, v in ex.items(): print("   ", k, v[:14])
    json.dump(N, open(os.environ.get("OUT", f"/tmp/rl/new_{rec}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
