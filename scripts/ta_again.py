"""What is said again and again: a second look at the stretches in which something is heard and no word is lit (a reciter who goes back to the same
words two or three times). The letters heard there are laid on the words around the place, and may go back to any of them.
  python3 scripts/ta_again.py <folder of the letters heard: hyp/*.json, tafsir_audio.py dump> [books]      after ta_merge.py: data/at/<book>/<surah>.json is added to"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from ta_book import *
HERE = os.path.dirname(os.path.abspath(__file__)); AT = os.path.join(HERE, "../data/at"); FILE = {"gharib": "muyassar"}; LEAD = -12
IMLA = json.load(open(os.path.join(HERE, "../data/st/imla.json"), encoding="utf8"))["t"]
JUMP, IN, OUT_, WASTE = 1.7, .6, 1.4, .55      # what it costs to go to another word, to leave the text, to come back to it, and a letter that belongs to none

def shown(id, s, d):
    """the words of a surah in the order in which they stand on the screen: [(block, the app's number of the word, its letters, (ayah, word) when it is of a recited piece)]"""
    o = []
    for bi, b in enumerate(blocks(id, s)):
        b["q"] = None; L = [x.translate(FOLD) for x in spoken(b)]; n = d["n"][bi]; at = n; Q = collections.defaultdict(list); assert len(L) == n, (id, s, bi)
        for k, pos, a, i0, i1 in d["q"]:
            if k != bi: continue
            q = IMLA[s - 1][a - 1].split(" ")         # the everyday spelling has the long vowels that the mushaf writes above the line
            for i in range(i0, i1 + 1): Q[pos].append((bi, at + i - i0, said(q[i], s, a, i == 0).translate(FOLD), (a, i)))
            at += i1 - i0 + 1
        for i in range(n + 1): o += Q[i] + ([(bi, i, L[i], None)] if i < n else [])
    return o

def loops(x, C, far=None, before=None):
    """the letters x laid on the words C (their letters), each word after the one before it or after a jump (far: what it costs more to go to a word; before: for each word the ones it follows, or -1): [(word, first letter, last letter, how many of its letters are heard)]"""
    far = np.zeros(len(C)) if far is None else far; before = [np.arange(-1, len(C) - 1)] if before is None else before; n = len(x); m = np.array([len(c) for c in C]); o = np.concatenate([[0], np.cumsum(m + 1)]); S = o[-1]; first, last = o[:-1], o[1:] - 1; seg = np.repeat(np.arange(len(C)), m + 1); k = np.arange(S) - first[seg]
    L = np.zeros(S, "<U1"); L[k > 0] = list("".join(C)); own = k > 0; big = seg * 2e3
    X = np.full(S, np.inf); X[first] = far; G = 0.; P = np.zeros((n + 1, S), np.int8); J = np.zeros(n + 1, np.int32); GP = np.zeros(n + 1, np.int32)      # how each place was come to: 1 letter, 2 letter too many, 3 letter missing, 5 a jump, 6 from outside, 7 and 8 the word before
    def close(X, G, i):
        def lack(X):                                  # letters of a word that are not heard
            y = np.minimum.accumulate(X - k - big) + k + big; z = y < X - 1e-6; X[z] = y[z]; P[i][z] = 3
        lack(X); e = X[last]; j = int(np.argmin(e)); 
        for q, B in enumerate(before): y = np.where(B < 0, np.inf, e[B]); z = y < X[first] - 1e-6; X[first[z]] = y[z]; P[i][first[z]] = 7 + q
        b, how = (e[j] + JUMP, 5) if e[j] + JUMP <= G + OUT_ else (G + OUT_, 6); z = b + far < X[first] - 1e-6; X[first[z]] = (b + far)[z]; P[i][first[z]] = how; J[i] = j
        lack(X); GP[i] = -1
        if e[j] + IN < G: G = e[j] + IN; GP[i] = j
        return X, G
    X, G = close(X, G, 0)
    for i in range(1, n + 1):
        c = x[i - 1]; a = np.concatenate([[np.inf], X[:-1]]) + (L != c); a[~own] = np.inf; b = X + 1; b[~own] = np.inf; Y = np.minimum(a, b); P[i] = np.where(a <= b, 1, 2); X, G = close(Y, G + WASTE, i)
    e = X[last]; j = int(np.argmin(e)); i = n; O = []; cur = None; s = last[j] if e[j] <= G else -1; guard = 0
    while guard < 9 * (n + S):
        guard += 1
        if s < 0:                                     # outside
            if GP[i] >= 0: s = last[GP[i]]; continue
            if i == 0: break
            i -= 1; continue
        w = seg[s]
        if cur is None or cur[0] != w or cur[4]: cur = [int(w), None, None, 0, False]; O.append(cur)
        p = P[i][s]
        if k[s] == 0:
            cur[4] = True
            if p >= 7: s = last[before[p - 7][w]]
            elif p == 5: s = last[J[i]]
            elif p == 6: s = -1
            else: break
            continue
        if p == 1:
            if L[s] == x[i - 1]: cur[3] += 1; cur[1] = i - 1; cur[2] = i - 1 if cur[2] is None else cur[2]
            i -= 1; s -= 1
        elif p == 2: i -= 1
        elif p == 3: s -= 1
        else: break
    return [c[:4] for c in reversed(O) if c[1] is not None]

def runs(x, C, far=None, before=None):
    """the words found by loops() that can be trusted, in runs of words that follow each other"""
    W = [w for w in loops(x, C, far, before) if w[3] >= .5 * len(C[w[0]])]; R = []; before = [np.arange(-1, len(C) - 1)] if before is None else before
    for w in W:
        if R and any(B[w[0]] == R[-1][-1][0] for B in before) and w[1] - R[-1][-1][2] < 5: R[-1].append(w)
        else: R.append([w])
    o = []
    for r in R:
        hit = sum(w[3] for w in r); own = sum(len(C[w[0]]) for w in r); span = r[-1][2] - r[0][1] + 1
        if hit >= (4 if len(r) == 1 else 5) and hit >= (.8 if len(r) == 1 else .66) * max(own, span * .9): o.append(r)
    return o

def around(O, Q, p, n):
    """the words that may be said between word p and word n: those near them, and the recited ayahs of their blocks and of the blocks next to these. Where the words do not follow each other, None stands between"""
    S = set(range(max(0, p - 80), min(len(O), p + 30))) | set(range(max(0, n - 80), min(len(O), n + 12)))
    for b in {O[p][0], O[n][0]}:
        for c in (b - 1, b, b + 1): S |= Q.get(c, set())
    o = []
    for i in sorted(S):
        if o and o[-1] != i - 1: o.append(None)
        o.append(i)
    return o

def follows(O, A):
    """for every one of these words the one it follows: on the screen, and in the Quran (an ayah may stand in pieces, with what is said about each between them)"""
    k = {q: i for i, q in enumerate(A) if q is not None}; at = collections.defaultdict(list); one, two = np.full(len(A), -1), np.full(len(A), -1); last = {}
    for q, i in k.items():
        if q - 1 in k: one[i] = k[q - 1]
        if O[q][3]: at[O[q][3]].append(q); a, w = O[q][3]; last[a] = max(last.get(a, 0), w)
    for q, i in k.items():
        if not O[q][3]: continue
        a, w = O[q][3]; v = at.get((a, w - 1)) if w else at.get((a - 1, last.get(a - 1, -1)))
        if v: two[i] = k[min(v, key=lambda y: (y > q, abs(y - q)))]
    return one, two

def main(H, only):
    SRC_ = json.load(open(f"{HERE}/ta_src.json"))
    for id in only or ("saadi", "moyassar", "jalalayn", "gharib", "siraj"):
        key = {u: k for k, u, _ in SRC_[FILE.get(id, id)]}; U = json.load(open(f"{AT}/{id}.json"))["u"]; hyp = {}; T = collections.Counter()
        for s in range(1, 115):
            f = f"{AT}/{id}/{s}.json"; d = json.load(open(f))
            if not d["g"]: continue
            O = shown(id, s, d); at = {(b, w): i for i, (b, w, *_) in enumerate(O)}; Q = collections.defaultdict(set); by = collections.defaultdict(list)
            for i, (b, w, *_) in enumerate(O):
                if w >= d["n"][b]: Q[b].add(i)
            for g, b, w, t, st, e in d["r"]:
                for j in range(len(st) + 1): n = t + st[j] if j < len(st) else e; by[g].append((t, n, at[b, w + j])); t = n
            for g, (fi, a, z) in enumerate(d["g"]):
                k = key[U[fi][0]]
                if k not in hyp: x = json.load(open(f"{H}/{FILE.get(id, id)}_{k}.json")); hyp.clear(); hyp[k] = (x["hyp"].translate(FOLD), np.cumsum(x["hf"]) * 2 + LEAD)
                h, tm = hyp[k]; L = sorted(by[g]); I = []                      # I: words that follow each other without a pause
                for x in L:
                    if I and x[2] == I[-1][-1][2] + 1 and x[0] - I[-1][-1][1] < 80: I[-1].append(x)
                    else: I.append([x])
                # a word or two that stand alone between stretches without light may be found by chance: they are looked at once more, together with these
                weak = [0 < i < len(I) - 1 and len(v) < 3 and sum(len(O[x[2]][2]) for x in v) < 9 and max(v[0][0] - I[i - 1][-1][1], I[i + 1][0][0] - v[-1][1]) >= 80 and v[0][2] != I[i - 1][-1][2] + 1 and v[-1][2] != I[i + 1][0][2] - 1 for i, v in enumerate(I)]; new = []; i = 0
                while i < len(I):
                    new += I[i]; m = i + 1
                    while m < len(I) and weak[m]: m += 1
                    if m == len(I): break
                    p0, p1, p = I[i][-1]; n0, _, n = I[m][0]; W = [x for v in I[i + 1:m] for x in v]; i = m
                    if n0 - p1 < 80: new += W; continue
                    j0, j1 = np.searchsorted(tm, [p1 - 3, n0 - 3])
                    if j1 - j0 < 5: new += W; continue
                    A = around(O, Q, p, n); C = [O[q][2] or "." if q is not None else "...." for q in A]; far = np.array([0 if q is not None and min(abs(q - p), abs(q - n)) <= 90 else .4 for q in A]); X = []; hit = 0; before = follows(O, A)
                    for r in runs(h[j0:j1], C, far, before):
                        # a word or two in another block, or one word far from the place, may be chance, and the page would jump there and back
                        q = [A[w] for w, *_ in r]; own = O[q[0]][0] in (O[p][0], O[n][0])
                        if not own and (len(r) < 3 or sum(x[3] for x in r) < 10) or len(r) == 1 and min(abs(q[0] - p), abs(q[0] - n)) > 12: continue
                        for w, x0, x1, c in r: t = max(int(tm[j0 + x0]), X[-1][0] + 1 if X else p1); X.append((t, max(t, min(int(tm[j0 + x1]) + 10, n0)), A[w])); hit += c
                    if id in LONG and (n0 - p1 > 2500 or hit < .5 * (j1 - j0)): X, hit = [], 0      # the long tafsirs: what is said and is not in the text is said once, and is not the words around it again
                    if W and hit < sum(len(O[x[2]][2]) for x in W): X = W
                    T["stretches"] += 1; T["seconds"] += (n0 - p1) / 100; T["seconds lit before"] += sum(x[1] - x[0] for x in W) / 100; T["seconds lit"] += sum(x[1] - x[0] for x in X) / 100; T["words"] += len(X) - len(W); new += X
                by[g] = new
            R = []
            for g in range(len(d["g"])):
                last = None
                for t, e, i in sorted(by[g]):
                    b, w = O[i][:2]
                    if last and last[:2] == (b, w - 1) and t - last[2] < 150: t = max(t, last[3]); R[-1][4].append(t - last[3]); R[-1][5] = max(e, t)
                    else: t = max(t, last[3]) if last else t; R.append([g, b, w, t, [], max(e, t)])
                    last = (b, w, e, t)
            T["rows"] += len(R) - len(d["r"]); d["r"] = R; json.dump(d, open(f, "w"), separators=(",", ":"))
        print(id, {k: round(v) for k, v in T.items()}, flush=True)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None)
