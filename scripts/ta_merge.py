"""The placed words (pl/<id>_<key>.json, tafsir_audio.py place) -> what the app reads: data/at/<book>.json, data/at/<book>/<surah>.json
  python3 scripts/ta_merge.py <folder of the placed files> [books]     (the texts are taken from $TX; toc.json there: where Chrome lands in files with a table)"""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); from ta_book import *
D, only = sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None; SRC_ = json.load(open(os.path.join(os.path.dirname(__file__), "ta_src.json"))); FILE = {"gharib": "muyassar"}
TOC = json.load(open(f"{D}/toc.json")) if os.path.exists(f"{D}/toc.json") else {}; LINES = {"saadi", "moyassar", "juzayy", "fath"}; WRONG = {("moyassar", "094")}      # the uploader's file 094 holds surah 95 once more: surah 94 is not in the recording
OUT = os.path.join(os.path.dirname(__file__), "../data/at")
def word(s, a, i):
    """the app's own number of a word of the mushaf: a sajda sign is none, and in 15:7 two are one"""
    n = len(QPC[s - 1][a - 1]) - (QPC[s - 1][a - 1][-1].startswith("#")); i = i - 1 if (s, a) == (15, 7) and i else i
    return min(i, n - 1 - ((s, a) == (15, 7)))
def count(s, a): return word(s, a, 999) + 1
def quotes(b):
    """for every word of a block's text: the first and the last word of the quotation it stands in, or None"""
    o, n = [], 0
    for t, _ in b["p"]:
        d = None
        for m in re.finditer(r"[{﴿]|[}﴾]|[^\s{}﴿﴾]+", t):
            x = m[0]
            if x in "{﴿": d = n
            elif x in "}﴾":
                if d is not None: o[d:n] = [(d, n - 1)] * (n - d)
                d = None
            elif RXA.search(x): o.append(None); n += 1
    return o
def outside(s, B, R, I, rep):
    """a recited ayah does not stand inside a quotation of the text: when the words before it in the quotation are its own first words, they are the reciter's too; the ayah stands before the quotation then, otherwise after it"""
    W = [[r[0], r[1], r[2] + j, t, e, n] for n, r in enumerate(R) for j, (t, e) in enumerate(zip([r[3] + sum(r[4][:j]) for j in range(len(r[4]) + 1)], [r[3] + sum(r[4][:j + 1]) for j in range(len(r[4]))] + [r[5]]))]
    at = collections.defaultdict(list); first = {}
    for x in W:
        if x[1] < 0: at[x[0], x[2]].append(x)
        else: first.setdefault(x[1], x[3])
    G = collections.defaultdict(list); S, T = {}, {}
    for q in I: G[q[1], q[2]].append(q)
    for (b, pos), L in G.items():
        if b not in S: S[b] = quotes(B[b]); T[b] = [skel(w) for t, _ in B[b]["p"] for w in split(t)]
        sp = S[b][pos] if 0 < pos < len(S[b]) else None
        if not sp or sp[0] >= pos: continue
        q = L[0]; st, en = sp; k = pos - st; A = [skel(w) for w in QPC[s - 1][q[3] - 1]]; t0 = first.get(q[0]); n = 0
        while n < k and q[4] - 1 - n >= 0 and T[b][pos - 1 - n] == A[q[4] - 1 - n]: n += 1
        if n == k and t0 is not None:
            for w in range(st, pos):
                E = [x for x in at[b, w] if t0 - 400 - 180 * k <= x[3] <= t0]
                if E: E[-1][1] = q[0]; E[-1][2] = q[4] - k + w - st
            q[4] -= k; new = st; rep["recited pieces drawn out of a quotation"] += 1
        else: new = st if t0 is not None and any(x[3] > t0 for w in range(pos, en + 1) for x in at[b, w]) else en + 1; rep["recited pieces moved off a quotation"] += 1
        for x in L: x[2] = new
    o = []
    for x in sorted(W, key=lambda x: x[3]):
        y = o[-1] if o else None
        if y and y[:2] == x[:2] and y[2] + len(y[4]) + 1 == x[2] and (x[5] == y[6] or x[3] - y[5] < 150): y[4].append(x[3] - y[3] - sum(y[4])); y[5:] = [x[4], x[5]]
        else: o.append([x[0], x[1], x[2], x[3], [], x[4], x[5]])
    return [y[:6] for y in o]
P = collections.defaultdict(dict)
for f in glob.glob(f"{D}/*_*.json"):
    x = json.load(open(f))
    if (x["id"], x["key"]) not in WRONG: P[x["id"]][x["key"]] = x
for id in P:
    if only and id not in only: continue
    keys = [k for k, *_ in SRC_[FILE.get(id, id)]]; url = {k: u for k, u, _ in SRC_[FILE.get(id, id)]}; X = P[id]; U = []; no = {}
    for k in keys:
        if k not in X: continue
        i = X[k]["info"]; no[k] = len(U); t = TOC.get(f"{id}:{k}"); U.append([url[k], round(X[k]["dur"]), i["sz"]] + ([0, t[0], t[1]] if t else [1]))
    if id in LONG:
        for k in [k for k in X if k.endswith("b") and k[:-1] in X]:      # two copies of a sitting: the one in which more is read
            n = [sum(len(r[4]) + 1 for r in X[q]["runs"]) for q in (k, k[:-1])]; print("two copies:", k, n); del X[k if n[0] < n[1] else k[:-1]]
        for x in X.values():                         # a word here and there of blocks before the first one that is read, or after the last, is chance
            c = collections.Counter()
            for r in x["runs"]: c[r[0]] += (len(r[4]) + 1) * (r[1] < 0)
            j = [q for q in c if c[q] >= 20] or list(c); j0, j1 = min(j), max(j)
            m = [max(1, sum(len(split(t)) for t, _ in b["p"])) for s in range(x["from"][0], x["to"][0] + 1) for b in blocks(id, s)]; f = x["from"][1]
            while j0 > 0 and c[j0 - 1] / m[f + j0 - 1] > .4: j0 -= 1      # a short block
            while c[j1 + 1] and c[j1 + 1] / m[f + j1 + 1] > .4: j1 += 1
            n = len(x["runs"]); x["runs"] = [[max(j0, r[0])] + r[1:] if r[1] >= 0 else r for r in x["runs"] if r[1] >= 0 or j0 <= r[0] <= j1]; rep0 = n - len(x["runs"])
            for q in x["ins"]:
                if q[0] < j0: q[0], q[1] = j0, 0
            if rep0: print("chance words at the edges:", x["key"], rep0, end="; ")
    # what each file has of each surah
    by = collections.defaultdict(list); tails = []; rep = collections.Counter(); hours = sum(x["dur"] for x in X.values()) / 3600
    for k in keys:
        if k not in X: continue
        x = X[k]; S = {s: blocks(id, s) for s in range(x["from"][0], x["to"][0] + 1)}; B = [(s, i) for s in S for i in range(len(S[s]))]; b0 = B.index(tuple(x["from"])); L = collections.defaultdict(lambda: [[], []])
        back = {n for n, q in enumerate(x["ins"]) if len(q) > 6 and b0 + q[0] > 0}      # the last words of a surah, put before the next one's first block: they belong to the end of the block before
        for r in x["runs"]: s, b = B[b0 + r[0] - (r[1] in back)]; L[s][0].append([b] + r[1:])
        for n, q in enumerate(x["ins"]): s, b = B[b0 + q[0] - (n in back)]; L[s][1].append([n, b, -1 if n in back else q[1]] + q[2:6])
        o = sorted(s for s in L if L[s][0])
        for a, b in zip(o, o[1:]):                   # a word or two of the next surah that are taken for heard before this one is over
            t = min(r[3] for r in L[b][0]); y = [r for r in L[a][0] if r[3] > t]      # and the other way round: a last word of this surah that is taken for heard after the next one has begun
            if y and sum(len(r[4]) + 1 for r in y) <= 3 and len(y) < len(L[a][0]) and sum(len(r[4]) + 1 for r in L[b][0] if r[3] < y[0][3]) >= 12: L[a][0][:] = [r for r in L[a][0] if r[3] <= t]; rep["words after their surah"] += len(y)
            z = max(r[3] for r in L[a][0]); x = [r for r in L[b][0] if r[3] < z]
            if x and sum(len(r[4]) + 1 for r in x) <= 5: L[b][0][:] = [r for r in L[b][0] if r[3] >= z]; rep["words before their surah"] += len(x)
        for j, s in enumerate(o):
            R = L[s][0]; a, z = min(r[3] for r in R), max(r[5] for r in R); one = len(o) == 1 and x["from"][1] == 0 and x["to"] == [s, len(S[s]) - 1] and id not in ("jalalayn", "siraj") and k != "87"
            if id in LONG:                           # a surah begins where the one before it is over, with what the reader says before its first word; and a sitting goes on to its last word
                a = max(r[5] for r in L[o[j - 1]][0]) + 90 if j else 0 if B[b0][1] == 0 else max(0, a - 30); end = round(X[k]["dur"] * 100); far = j + 1 == len(o) and end - z > 6000; z = z + 90 if j + 1 < len(o) or far else end
                if far: tails.append((k, s, z, end))
                by[s].append((k, min(a, min(r[3] for r in R)), z, R, L[s][1])); continue
            by[s].append((k, 0 if one else max(0, a - 30), round(x["dur"] * 100) if one else (min(r[3] for r in L[o[j + 1]][0]) - 30 if j + 1 < len(o) else z + 90), R, L[s][1]))
    for s in by:                                     # a few loose words at the head of a sitting are its opening, not the surah of the sitting before
        if len(by[s]) > 1: by[s] = [p for p in by[s] if sum(len(r[4]) + 1 for r in p[3]) >= 25]
    first = {}                                       # what is said at the end of a sitting after its last word of the text: the introduction of the next surah, when the next sitting begins with that and the book has no text for it, otherwise more on this one
    for s in sorted(by, reverse=True):
        for p in by[s]: first[p[0]] = s
    for k, s, z, end in tails:
        n = next((q for q in keys[keys.index(k) + 1:] if q in first), None)
        if id not in INTRO and n and first[n] == s + 1 and by[s + 1][0][0] == n: by[s + 1].insert(0, (k, z, end, [], [])); rep["introductions at the end of a sitting"] += 1
        else:
            for i, p in enumerate(by[s]):
                if p[0] == k: by[s][i] = (k, p[1], end, *p[3:]); rep["longer endings"] += 1
    os.makedirs(f"{OUT}/{id}", exist_ok=True)
    for s in surahs(id):
        if s not in by: rep["surahs without sound"] += 1      # the text alone
        B = blocks(id, s); N = [sum(len(split(t)) for t, _ in b["p"]) for b in B]; Q = collections.defaultdict(list); at = {}
        # the pieces that are recited: those that touch each other are one; the same piece in two files is one
        if id in LINES: by[s] = [(k, a, z, outside(s, B, R, I, rep), I) for k, a, z, R, I in by[s]]
        for g, (k, _, _, R, I) in enumerate(by[s]):
            for n, b, pos, a, i0, i1, h in I:
                if id not in LINES and pos == 0 and b and a < B[b]["a"] and B[b - 1]["a"] <= a <= B[b - 1]["z"]: b, pos = b - 1, -1      # the last words of the ayah before stay with it
                pos = N[b] if pos < 0 else pos; i0, i1 = word(s, a, i0), word(s, a, i1); L = Q[b]; hit = None
                for q in reversed(L):
                    if q["pos"] == pos and q["a"] == a and i0 <= q["i1"] + 1 and i1 >= q["i0"] - 1 or (g and q["g"] != g and q["a"] == a and q["i0"] <= i0 and q["i1"] >= i1 and abs(q["pos"] - pos) < 12): hit = q; break
                    if q["g"] == g: break
                if hit: hit["i0"] = min(hit["i0"], i0); hit["i1"] = max(hit["i1"], i1); hit["h"] += h
                else: hit = {"pos": pos, "a": a, "i0": i0, "i1": i1, "h": h, "g": g, "b": b}; L.append(hit)
                at[(g, n)] = hit
        for b in Q:                                  # in one place an ayah stands once, and the ayahs in their order, also when the reciter goes back
            new = {}
            for q in Q[b]:
                y = new.setdefault((q["pos"], q["a"]), q)
                if y is not q: y["i0"] = min(y["i0"], q["i0"]); y["i1"] = max(y["i1"], q["i1"]); y["h"] += q["h"]; q["to"] = y
            Q[b] = [new[k] for k in sorted(new)]
        if id in LINES and s:                        # an ayah stands whole: a word or two at its ends that were not heard are shown with it, and one that is not recited at all stands before what is said about it
            seen = collections.defaultdict(list)
            for b in sorted(Q):
                for q in Q[b]: seen[q["a"]].append(q)
            for a, L in seen.items():                # a word or two of an ayah that is recited in another place are a slip of the listening; and where it goes on in the next place, no word stands in both
                m = max(q["i1"] - q["i0"] for q in L); K = []
                for q in L:
                    if q["i1"] - q["i0"] < min(2, m): q["gone"] = True; rep["loose words left out"] += 1
                    else: K.append(q)
                for x, y in zip(K, K[1:]):
                    n = x["i1"] - y["i0"] + 1
                    if 0 < n <= 2 and y["i1"] > x["i1"] and x["i1"] - n >= x["i0"]: x["i1"] -= n
                L[:] = K
            for b in Q: Q[b] = [q for q in Q[b] if "gone" not in q]
            for a in range(1, len(QPC[s - 1]) + 1):
                n = count(s, a); L = seen.get(a, []); have = set(i for q in L for i in range(q["i0"], q["i1"] + 1)); miss = [i for i in range(n) if i not in have]
                if not miss: continue
                if L:
                    for i in miss:
                        q = min(L, key=lambda q: min(abs(q["i0"] - i), abs(q["i1"] - i))); 
                        if i == q["i0"] - 1: q["i0"] = i
                        elif i == q["i1"] + 1: q["i1"] = i
                    for i in reversed(miss):
                        for q in L:
                            if i == q["i0"] - 1: q["i0"] = i
                    have = set(i for q in L for i in range(q["i0"], q["i1"] + 1)); rep["ayahs with words that are not recited"] += 1
                    if len(have) < n: rep["words of ayahs not shown"] += n - len(have)
                else:
                    b = next((i for i, b in enumerate(B) if b["a"] and b["a"] <= a <= b["z"]), None)
                    if b is None: b = next((i for i, b in enumerate(B) if b["a"] and b["a"] > a), len(B) - 1)
                    Q[b].insert(0, {"pos": 0, "a": a, "i0": 0, "i1": n - 1, "h": 0, "g": 0, "b": b}); rep["ayahs not recited"] += 1
            for b in Q: Q[b].sort(key=lambda q: (q["pos"], q["a"]))
        qs = []
        for b in sorted(Q):
            n = N[b]
            for q in Q[b]: q["at"] = n; n += q["i1"] - q["i0"] + 1; qs.append([b, q["pos"], q["a"], q["i0"], q["i1"]])
        rs, ns = [], 0
        for g, (k, _, _, R, I) in enumerate(by[s]):
            for b, p, i, t, d, e in R:
                if p >= 0:
                    q = at[(g, p)]; q = q.get("to", q)
                    if "gone" in q: continue
                    b = q["b"]; w = word(s, q["a"], i); n = q["i1"] - w + 1; i = q["at"] + w - q["i0"]
                    if n < 1 or w < q["i0"]: continue
                    if len(d) >= n: e = t + sum(d[:n]); d = d[:n - 1]
                rs.append([g, b, i, t, d, e]); ns += len(d) + 1
        rep["words"] += ns; rep["text"] += sum(N); rep["read"] += len({(r[1], r[2] + j) for r in rs for j in range(len(r[4]) + 1)}); rep["shown"] += sum(N) + sum(q[4] - q[3] + 1 for q in qs)
        o = {"g": [[no[k], a, z] for k, a, z, _, _ in by[s]], "n": N, "q": qs, "r": rs}
        if id in LONG and any(not b["a"] for b in B): o["p"] = sum(not b["a"] for b in B)      # so many blocks are the introduction
        json.dump(o, open(f"{OUT}/{id}/{s}.json", "w"), separators=(",", ":"))
    json.dump({"u": U, **({"i": INTRO[id]} if id in INTRO else {})}, open(f"{OUT}/{id}.json", "w"), separators=(",", ":"))
    print(id, len(U), "files,", round(hours, 1), "h,", dict(rep), f"{100 * rep['read'] / max(1, rep['shown']):.1f} % of the words shown are read;", sum(os.path.getsize(f) for f in glob.glob(f"{OUT}/{id}/*.json")) // 1024, "KB")
