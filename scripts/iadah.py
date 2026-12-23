"""Words that the reciter says again (after a pause he goes back a few words), found on the letters that were heard: the cheapest way
through the letters of the ayah in which he may, at a price, go back from the end of a word to the start of an earlier one."""
import numpy as np
LIKE = {c: i for i, g in enumerate(["اأإآءىيئ", "هة", "ؤو", "تط", "سصث", "ذزظ", "دض", "كق"], 1) for c in g}      # letters that are easily taken for each other
def cost(a, b): return 0.0 if a == b else .3 if LIKE.get(a) and LIKE.get(a) == LIKE.get(b) else 1.0
def readings(W, h, J=3.2):
    """W: the letters of each word, h: the letters heard -> the words in the order in which they are read; what that costs; what it costs without going back"""
    ref = "".join(W); L = len(ref); off = np.cumsum([0] + [len(w) for w in W]); st, en = off[:-1], off[1:]; idx = np.arange(L + 1); al = sorted(set(h)); CA = {c: np.array([cost(r, c) for r in ref], np.float32) for c in al}
    def go(J):
        D = idx.astype(np.float32); T = len(h); BK = np.zeros((T + 1, L + 1), np.int8); FR = {}; BK[0] = 2; BK[0, 0] = 0       # 1 both, 2 only in the text, 3 only heard, 4 goes back
        for t in range(1, T + 1):
            up = D + 1; dg = np.full(L + 1, 1e9, np.float32); dg[1:] = D[:-1] + CA[h[t - 1]]; X = np.minimum(up, dg); b = np.where(dg <= up, 1, 3).astype(np.int8)
            c = np.minimum.accumulate(X - idx) + idx; b = np.where(c < X - 1e-6, 2, b).astype(np.int8); X = c
            if J is not None:
                e = X[en]; best = len(e) - 1; go_ = []
                for q in range(len(e) - 1, -1, -1):
                    if e[q] <= e[best]: best = q
                    if e[best] + J < X[st[q]] - 1e-6: go_.append((q, best))
                if go_:
                    X = X.copy()
                    for q, z in go_: X[st[q]] = e[z] + J; b[st[q]] = 4; FR[(t, int(st[q]))] = int(en[z])
                    c = np.minimum.accumulate(X - idx) + idx; b = np.where(c < X - 1e-6, 2, b).astype(np.int8); X = c
            BK[t] = b; D = X
        return float(D[L]), BK, FR
    c0 = go(None)[0]; c1, BK, FR = go(J); t, p = len(h), L; own = np.searchsorted(off, np.arange(L), "right") - 1; parts = [[]]
    while t or p:
        k = BK[t, p]
        if k == 1: parts[-1].append(int(own[p - 1])); t -= 1; p -= 1
        elif k == 2: parts[-1].append(int(own[p - 1])); p -= 1
        elif k == 3: t -= 1
        elif k == 4: parts.append([]); p = FR[(t, p)]
        else: break
    out = [w for part in reversed(parts) for w in sorted(set(part))]
    for i, w in enumerate(W):                                  # a sign without letters (the mark of a sajdah) goes with the word before it
        if not w and i not in out: k = max((j for j, v in enumerate(out) if v == i - 1), default=-1); out.insert(k + 1, i)
    return out, c1, c0
