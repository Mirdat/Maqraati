"""The placed words (pl/<id>_<key>.json, tafsir_audio.py place) -> what the app reads: data/at/<book>.json, data/at/<book>/<surah>.json
  python3 scripts/ta_merge.py <folder of the placed files> [books]     (the texts are taken from $TX; toc.json there: where Chrome lands in files with a table)"""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); from ta_book import *
D, only = sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None; SRC_ = json.load(open(os.path.join(os.path.dirname(__file__), "ta_src.json"))); FILE = {"gharib": "muyassar"}
TOC = json.load(open(f"{D}/toc.json")) if os.path.exists(f"{D}/toc.json") else {}; LINES = {"saadi", "moyassar"}; WRONG = {("moyassar", "094")}      # the uploader's file 094 holds surah 95 once more: surah 94 is not in the recording
OUT = os.path.join(os.path.dirname(__file__), "../data/at")
def word(s, a, i):
    """the app's own number of a word of the mushaf: a sajda sign is none, and in 15:7 two are one"""
    n = len(QPC[s - 1][a - 1]) - (QPC[s - 1][a - 1][-1].startswith("#")); i = i - 1 if (s, a) == (15, 7) and i else i
    return min(i, n - 1 - ((s, a) == (15, 7)))
def count(s, a): return word(s, a, 999) + 1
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
    # what each file has of each surah
    by = collections.defaultdict(list); rep = collections.Counter(); hours = sum(x["dur"] for x in X.values()) / 3600
    for k in keys:
        if k not in X: continue
        x = X[k]; S = {s: blocks(id, s) for s in range(x["from"][0], x["to"][0] + 1)}; B = [(s, i) for s in S for i in range(len(S[s]))]; b0 = B.index(tuple(x["from"])); L = collections.defaultdict(lambda: [[], []])
        back = {n for n, q in enumerate(x["ins"]) if len(q) > 6 and b0 + q[0] > 0}      # the last words of a surah, put before the next one's first block: they belong to the end of the block before
        for r in x["runs"]: s, b = B[b0 + r[0] - (r[1] in back)]; L[s][0].append([b] + r[1:])
        for n, q in enumerate(x["ins"]): s, b = B[b0 + q[0] - (n in back)]; L[s][1].append([n, b, -1 if n in back else q[1]] + q[2:6])
        o = sorted(s for s in L if L[s][0])
        for j, s in enumerate(o):
            R = L[s][0]; a, z = min(r[3] for r in R), max(r[5] for r in R); one = len(o) == 1 and x["from"][1] == 0 and x["to"] == [s, len(S[s]) - 1] and id not in ("jalalayn", "siraj") and k != "87"
            by[s].append((k, 0 if one else max(0, a - 30), round(x["dur"] * 100) if one else (min(r[3] for r in L[o[j + 1]][0]) - 30 if j + 1 < len(o) else z + 90), R, L[s][1]))
    for s in by:                                     # a few loose words at the head of a sitting are its opening, not the surah of the sitting before
        if len(by[s]) > 1: by[s] = [p for p in by[s] if sum(len(r[4]) + 1 for r in p[3]) >= 25]
    os.makedirs(f"{OUT}/{id}", exist_ok=True)
    for s in range(1, 115):
        if s not in by: rep["surahs without sound"] += 1      # the text alone
        B = blocks(id, s); N = [sum(len(split(t)) for t, _ in b["p"]) for b in B]; Q = collections.defaultdict(list); at = {}
        # the pieces that are recited: those that touch each other are one; the same piece in two files is one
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
        for b in Q: Q[b] = [q for _, q in sorted(enumerate(Q[b]), key=lambda x: (x[1]["pos"], x[0]))]
        if id in LINES:                              # an ayah stands whole: a word or two at its ends that were not heard are shown with it, and one that is not recited at all stands before what is said about it
            seen = collections.defaultdict(list)
            for b in sorted(Q):
                for q in Q[b]: seen[q["a"]].append(q)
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
            for b in Q: Q[b] = [q for _, q in sorted(enumerate(Q[b]), key=lambda x: (x[1]["pos"], x[1]["a"] if x[1]["h"] == 0 else 0, x[0]))]
        qs = []
        for b in sorted(Q):
            n = N[b]
            for q in Q[b]: q["at"] = n; n += q["i1"] - q["i0"] + 1; qs.append([b, q["pos"], q["a"], q["i0"], q["i1"]])
        rs, ns = [], 0
        for g, (k, _, _, R, I) in enumerate(by[s]):
            for b, p, i, t, d, e in R:
                if p >= 0: q = at[(g, p)]; b = q["b"]; i = q["at"] + word(s, q["a"], i) - q["i0"]
                rs.append([g, b, i, t, d, e]); ns += len(d) + 1
        rep["words"] += ns; rep["text"] += sum(N); rep["read"] += len({(r[1], r[2] + j) for r in rs for j in range(len(r[4]) + 1)}); rep["shown"] += sum(N) + sum(q[4] - q[3] + 1 for q in qs)
        o = {"g": [[no[k], a, z] for k, a, z, _, _ in by[s]], "n": N, "q": qs, "r": rs}
        json.dump(o, open(f"{OUT}/{id}/{s}.json", "w"), separators=(",", ":"))
    json.dump({"u": U}, open(f"{OUT}/{id}.json", "w"), separators=(",", ":"))
    print(id, len(U), "files,", round(hours, 1), "h,", dict(rep), f"{100 * rep['read'] / max(1, rep['shown']):.1f} % of the words shown are read;", sum(os.path.getsize(f) for f in glob.glob(f"{OUT}/{id}/*.json")) // 1024, "KB")
