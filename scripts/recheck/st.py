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
def tlow(h, te, t, typ, lead=.7):
    """for how long the sound stays under the usual loudness around, just before the next ayah begins (s)"""
    dv = h.dv; i0, i1 = max(0, int((te - lead) * 50)), min(len(dv), int((t + .12) * 50)); a, b = max(0, int((te - 5) * 50)), min(len(dv), int((t + 5) * 50))
    p = float(np.percentile(dv[a:b], 75)); e = np.convolve(dv[max(0, i0 - 2):i1 + 2].astype(float), np.ones(5) / 5, "valid"); th = p - max(3.0, .3 * typ); best = cur = out = 0
    for v in e < th:
        if v: cur += 1 + out; out = 0
        elif cur and out < 2: out += 1
        else: cur = out = 0
        best = max(best, cur)
    return best * .02
def edges(h, O): return [(x, y, quiet(h.dv, int(x.te / .02), int(y.t / .02) + 1)) for x, y in zip(O, O[1:]) if y.w == x.w + 1 and h.W[x.w][0] == h.W[y.w][0] and h.W[x.w][1] != h.W[y.w][1] and h.W[x.w][1]]
def calib(rec, HS):
    """how deep the stops of this recording are: a dry studio recording falls much further than one with an echo; also file by file"""
    d = []; per = {}
    for h in HS:
        v = [q[1][0] for _, _, q in edges(h, occs(h))]; d += v
        if len(v) >= 25: per[str(h.n)] = round(float(np.median(v)), 1)
    d = np.array(d); typ = float(np.median(d[d >= 11])) if (d >= 11).sum() > 20 else 16.0
    if rec not in ("ranjdar",): RULES[rec] = dict(n=1, gap=.55, dip=max(8.5, .42 * typ - 1), sure=max(9.5, .42 * typ), mid=max(10.0, .62 * typ), typ=round(typ, 1), per=per)
    return RULES[rec]
def stopped(h, x, y, q):
    """does he stop between these two ayahs? > 0: yes. How far the sound falls, and for how long it stays low; in doubt they count as joined: better two ayahs together than a cut in the voice"""
    RU = RULES[h.rec]; z = h.dv[int(x.te / .02):int(y.t / .02) + 1] <= 15
    if (z[1:] & z[:-1]).any(): return 2.0                      # no sound at all for a moment: two takes were put together here
    if RU["n"] == 0: return q[0][0] - RU["sure"]
    typ = RU.get("per", {}).get(str(h.n), RU.get("typ", 16.0)); gap = y.t - x.te
    if not hasattr(h, "near"): E = edges(h, occs(h)); h.near = (np.array([p.te for p, _, _ in E]), np.array([v[1][0] for _, _, v in E], float))
    if len(h.near[0]) >= 9: i = int(np.searchsorted(h.near[0], x.te)); typ = min(typ, max(8.0, float(np.percentile(h.near[1][max(0, i - 9):i + 10], 80))))      # how deep the stops are around here: an echo or another room can come within a file
    v = (q[1][0] * min(1.6, max(.6, 16 / max(typ, 1))) - 8) / 4 + (tlow(h, x.te, y.t, typ) - .33) / .12 - .5
    if gap >= .8 and q[1][0] >= max(5, .36 * typ): v += min(2.0, 2 * (gap - .6))      # a second without a letter and not loud either
    return min(v, -.1) if gap < .6 and q[1][0] < .42 * typ else v      # a dip that is shallow for this recording, and no time either: no stop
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
        if not nxt or W[x.w][0] != W[y.w][0]: s = True         # he goes back, or leaves something out; and a surah always ends here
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
            seen = set(); foreign = 0; lastq = p
            for q in range(p, min(len(P), p + 60)):
                k = W[P[q][-1].w][:2]
                for o in P[q]: seen.add(o.w)
                if k not in fl or k < a or k[0] != a[0]:
                    continue
                e = AH.index(k) if k not in ix2 else ix2[k]
                if e < i: continue
                if e - i > 40: break
                lo, hi = fl[a][0], fl[k][1]; tot = sum(fl[AH[m]][2] for m in range(i, e + 1)); inside = sum(1 for w in seen if lo <= w <= hi and has[w]); foreign = sum(1 for r in range(p, q + 1) for o in P[r] if not lo <= o.w <= hi)
                lw = P[q][-1].w; ue = 0 if lw == hi else min(6, 1.5 * (hi - lw))
                v = c0 + un + ue + 4 * foreign + 3 * (tot - inside) + 2.5 * (e - i)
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
