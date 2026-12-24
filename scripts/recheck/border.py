import sys;sys.path.insert(0,"/tmp/rl")
from rl import *
from numpy.lib.stride_tricks import sliding_window_view as sw
def quiet(dv, i0, i1, span=100):
    """between two moments (20 ms steps): the deepest quiet: for several lengths, how many dB below the loudest just before and just after it stays that long"""
    n = len(dv); i0, i1 = max(0, i0), min(n, i1); a = max(0, i0 - span); e = dv[a:min(n, i1 + span)].astype(float); o = i0 - a; m = i1 - i0; out = []
    if m < 1: return [(0, i0)] * 4
    if m <= 12:                                                # a short stretch: step by step
        l = np.maximum.accumulate(np.concatenate([[e[:o + 1].max()], e[o + 1:o + m]])) if o < span else np.array([e[t - span:t + 1].max() for t in range(o, o + m)])
        r = np.array([e[t:t + span].max() for t in range(o, o + m)])
    else:
        l = sw(np.concatenate([np.full(span - o, -1e9), e[:o + m]]), span + 1).max(1); r = sw(np.concatenate([e[o:], np.full(span, -1e9)]), span).max(1)[:m]
    top = np.minimum(l, r); lo = max(0, o - 13); hi = min(len(e), o + m + 13); E = np.concatenate([np.full(max(0, 13 - (o - lo)), 200.0), e[lo:hi], np.full(max(0, 13 - (hi - o - m)), 200.0)])      # E[13]: moment i0
    for L in (5, 10, 15, 25):                                  # 0.1, 0.2, 0.3, 0.5 s
        z = E[13 - L // 2:13 + m + L - 1 - L // 2]; q = sw(z, L).max(1); d = top - q; k = int(np.argmax(d)); out.append((d[k], k + i0))
    return out
def borders(h):
    """between ayahs that follow each other in the reading: [(surah, ayah that ends, moment of its last letter, moment of the first letter of the next, how quiet it gets in between)]"""
    X = h.X; O = [w for p in X.passes() for w in p]; W = h.W; out = []
    for x, y in zip(O, O[1:]):
        a, b = W[x[0]], W[y[0]]
        if a[0] == b[0] and b[1] == a[1] + 1 and a[1] >= 1 and x[0] + 1 == y[0]: 
            # the last letter written, signs and vowels too
            j = np.searchsorted(h.rt, y[1] - 1e-6) - 1; tl = max(x[3], h.rt[j] if j >= 0 else 0)
            q = quiet(h.dv, int(x[3] / .02), int(y[1] / .02) + 1); out.append((a[0], a[1], x[3], tl, y[1], q))
    return out
if __name__ == "__main__":
    import pickle
    for rec in sys.argv[1:]:
        D = data(rec); F = files(D); B = []
        for k, (u, d, ay) in enumerate(F):
            if os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz"): B += borders(Heard(rec, k, ay))
        pickle.dump(B, open(f"/tmp/rl/b_{rec}.pkl", "wb")); g = np.array([b[4] - b[2] for b in B]); q = np.array([[v[0] for v in b[5]] for b in B])
        print(rec, "borders", len(B), "gap between letters (1,5,10,25,50,75,95 %)", np.percentile(g, [1, 5, 10, 25, 50, 75, 95]).round(2).tolist())
        for i, L in enumerate((.1, .2, .3, .5)): print("   stays quiet", L, "s: dB below", np.histogram(q[:, i], bins=[-99, 0, 3, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 40, 200])[0].tolist())
