"""Writes the new cuts, word times, repeats and joined ayahs of a recording."""
import sys;sys.path.insert(0,"/tmp/rl")
from build import *
def dips(snd, t0, t1, need=8.5, L=10):
    """the stops between two moments: [(moment the sound has gone, quietest, voice begins again, how deep)]"""
    dv = snd.h.dv; i0, i1 = int(t0 / FR), int(t1 / FR); out = []
    if i1 - i0 < 6: return out
    lo = max(0, i0 - 100); e = dv[lo:min(len(dv), i1 + 100)].astype(float); from numpy.lib.stride_tricks import sliding_window_view as sw
    q = sw(np.pad(e, (L // 2, L - 1 - L // 2), constant_values=200), L).max(1); P_ = np.pad(e, (100, 100), constant_values=-1); d = np.minimum(sw(P_, 101)[:len(e)].max(1), sw(P_, 101)[100:100 + len(e)].max(1)) - q
    c = [i for i in range(i0 - lo, i1 - lo) if d[i] >= need and q[i] <= q[max(0, i - 15):i + 16].min() + 1e-9]
    g = []
    for i in c:
        if g and i - g[-1][-1] <= 15: g[-1].append(i)
        else: g.append([i])
    for x in g:                                                # the voice around the quiet place
        a, z = x[0], x[-1]; b = q[a]; th = b + max(3.0, .4 * d[a]); 
        while a > 0 and e[a - 1] < th: a -= 1
        while z < len(e) - 1 and e[z + 1] < th: z += 1
        if (z - a) * FR >= .016 * L: out.append(((lo + a) * FR, (lo + (x[0] + x[-1]) // 2) * FR, (lo + z + 1) * FR, float(d[x[0]])))
    return out
ABSENT = {"khalid_ghamdi": {(2, 92), (2, 93), (76, 28)} | {(2, a) for a in range(135, 142)}}      # really not in the recording
def r2(x): return round(float(x), 2)
def make(rec, only=None):
    D, N, F, HH, OFF, LOG = build(rec, only); stat = collections.Counter(); diff = []; JN = collections.defaultdict(list); done = set()
    for k, v in HH.items():
        u, dur, ay = F[k]
        if len(v) < 3: continue
        h, (O, PH, U), Y, snd, _ = v; W = h.W; pos0 = {}
        for i, q in enumerate(W): pos0.setdefault(q[:2], i)
        old = {}
        def olds(s, a):
            if (s, a) not in old:
                e = D[str(s)]; w = e["w"][a - 1]; r = (e.get("r") or [None] * 999)[a - 1]; m = collections.defaultdict(list)
                for t, i in (r or [[t, i] for i, t in enumerate(w or [])]):
                    if i >= 0: m[i].append(t)
                old[(s, a)] = m
            return old[(s, a)]
        items = [(y, [a for a in y["A"] if a[1]], y["A"][0][1] == 0 and len(y["A"]) > 1) for y in Y]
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
                if newph: b = on0 if i == 0 else snd.pause(OC[i - 1].te, o.t)[2]; t = min(max(b, o.t - .5), o.t - .02)
                else: t = o.t - OFF
                if o.off > 0: t -= .05 * min(o.off, 5)
                if q[1] and q[0] == s and eo["segs"][q[1] - 1]:
                    # the present time stays when it fits the letters: after those of the word before, not after the first of this one (a long nasal sound at the start of a word is written late)
                    m = [x for x in olds(s, q[1]).get(q[2], []) if abs(x - t) <= (.16 if newph else .3) or not newph and OC[i - 1].te - .35 <= x <= o.t + .1 and t - x < 2.5]
                    if m: t = min(m, key=lambda x: abs(x - t))
                ev.append([t, o.w])
            known = [i for i, x in enumerate(ev) if x[0] is not None]
            for i in fill:
                i1 = max((k for k in known if k < i), default=None); i2 = min((k for k in known if k > i), default=None); t1 = ev[i1][0] if i1 is not None else on0; t2 = ev[i2][0] if i2 is not None else min(en, OC[-1].te + .3)
                i1 = i1 if i1 is not None else -1; i2 = i2 if i2 is not None else len(ev); z = [len(letters(W[ev[k][1]])) + 1 for k in range(max(0, i1), i2)]; g = t1 + (t2 - t1) * sum(z[:i - max(0, i1)]) / max(1, sum(z)); q = W[ev[i][1]]
                m = [x for x in (olds(s, q[1]).get(q[2], []) if q[1] and q[0] == s and eo["segs"][q[1] - 1] else []) if max(t1, ev[i - 1][0] if i and ev[i - 1][0] is not None else t1) + .03 < x < t2 - .03]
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
                t2 = E[at][0] if at < len(E) else cn; m = [x for x in (olds(s, a_).get(i_, []) if eo["segs"][a_ - 1] else []) if t1 + .03 < x < t2 - .03]
                if letters(flat[w]): stat["words not heard"] += 1
                if m: t = m[0]
                else:
                    nl = lambda q: len(letters(q)) + 1; j2 = p2 if p2 is not None else w + 1; j1 = p1 if p1 is not None else w
                    z = [nl(flat[x]) for x in range(j1, min(j2, tot))]; t = t1 + (t2 - t1) * sum(z[:w - j1]) / max(1, sum(z)) if sum(z) else (t1 + t2) / 2
                E.insert(at, [t, w]); first_t[w] = t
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
    json.dump(N, open(f"/tmp/rl/new_{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
