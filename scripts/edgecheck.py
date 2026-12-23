"""Edges between ayahs where a repeat may have been misread: an ayah that ends with its last words again (it may really be the long
vowel or a first reading of the next ayah), or whose last or first word lasts much too long (a repeat that was not noticed).
Every possible reading of the edge is laid on the sound; the one that fits clearly better than the reading in data/<rec>.json is
printed, and written to edges/<rec>.json in the form that recut.py takes.
  python3 scripts/edgecheck.py <rec>"""
import json, os, re, sys, time
sys.path.insert(0, "scripts")
import numpy as np
rec, sys.argv = sys.argv[1], ["edgecheck", "-"]
from align2 import get, decode, emissions, force2, words, QPC, SR

D = json.load(open(f"data/{rec}.json")); AR = re.compile("[\u0621-\u063a\u0641-\u064a\u0671]"); L = lambda w: len(AR.findall(w)) + (3 if "\u0653" in w else 0)
def events(x, i):
    w = (x.get("w") or [])[i]; r = (x.get("r") or [None] * len(x["segs"]))[i]
    return [tuple(v) for v in r] if r else [(t, k) for k, t in enumerate(w)]
def suspects():
    out = {}; first, last = [], []
    for s, x in D.items():
        for i, g in enumerate(x["segs"]):
            if not g or not (x.get("w") or [None] * len(x["segs"]))[i]: continue
            E, ws = events(x, i), QPC[int(s) - 1][i]; ks = [k for _, k in E]; N = len(x["w"][i])
            if len(ws) != N: continue
            last.append((int(s), i + 1, g[1] - E[-1][0], L(ws[ks[-1]])))
            if len(E) > 1: first.append((int(s), i + 1, E[1][0] - E[0][0], L(ws[0])))
            if ks[-1] == N - 1 and ks.count(N - 1) > 1: out[(int(s), i + 1)] = "ends with a repeat"
    for V, name in ((last, "long last word"), (first, "long first word")):
        d, n = np.array([v[2] for v in V]), np.array([v[3] for v in V])
        ex = {k: float(np.median(d[n == k]) if (n == k).sum() > 20 else np.median(d) * k / np.median(n)) for k in set(n.tolist())}; mad = np.median(np.abs(d - np.array([ex[k] for k in n.tolist()])))
        for s, a, t, k in V:
            if t > ex[k] + max(2.2, 6 * mad) and t > 1.9 * ex[k]:
                key = (s, a) if name == "long last word" else (s, a - 1)
                if key[1] >= 1: out.setdefault(key, name)
    return out

last = [None, None]; res = []; t_ = time.time(); C = suspects(); print(rec, "edges to look at:", len(C), flush=True)
for (s, a), why in sorted(C.items()):
    x = D[str(s)]; i = a - 1; N = len(x["w"][i]); u = (x["fs"][x["f"][i]] if "fs" in x else x)["u"]
    nx = i + 1 < len(x["segs"]) and x["segs"][i + 1] and x["w"][i + 1] and ("fs" not in x or x["f"][i + 1] == x["f"][i])
    if last[0] != u:
        try: last[:] = [u, decode(get(u))]
        except Exception as e: print("  !", s, a, e, flush=True); continue
    E1 = events(x, i); E2 = events(x, i + 1) if nx else []; k1 = [k for _, k in E1]; N2 = len(x["w"][i + 1]) if nx else 0
    f = k1.index(N - 1); p = max(0, f - 3); q = min(len(E2), 4)
    t0 = max(x["segs"][i][0], E1[p][0] - .15); t1 = E2[q][0] - .02 if q < len(E2) else (x["segs"][i + 1][1] if nx else x["segs"][i][1])
    if t1 - t0 > 60: continue
    now1, now2 = k1[p:], [k for _, k in E2[:q]]; b1 = k1[p:f + 1]; b2 = list(range(min(N2, max(now2) + 1))) if nx else []
    H = {(tuple(now1), tuple(now2))}
    for y in range(0, min(N, 9)): H.add((tuple(b1 + list(range(N - y, N))), tuple(now2))); H.add((tuple(b1 + list(range(N - y, N))), tuple(b2)))
    for z in range(1, min(N2, 9)): H.add((tuple(b1), tuple(list(range(z)) + b2)))
    if N2 and N2 <= 8: H.add((tuple(b1), tuple(list(range(N2)) + b2)))
    em = emissions(last[1][int(t0 * SR):int(t1 * SR)]); W1, W2 = words(s, a), words(s, a + 1) if nx else []; sc = {}
    for h in H:
        r = force2(em, 0, em.shape[0], [W1[k] for k in h[0]] + [W2[k] for k in h[1]])
        if r: sc[h] = r[2]
    h0 = (tuple(now1), tuple(now2))
    if not sc: continue
    best = max(sc, key=sc.get); d = sc[best] - sc.get(h0, -1e9)
    if best != h0 and d > 6:
        res.append({"rec": rec, "s": s, "a": a, "win": [round(t0, 2), round(t1, 2)], "read": [[a, list(best[0])]] + ([[a + 1, list(best[1])]] if nx else []), "gain": round(min(d, 9999), 1), "why": why, "was": [now1, now2]})
        print(f"{rec} {s}:{a} ({why}) {t0:.1f}-{t1:.1f}  {now1}|{now2} -> {list(best[0])}|{list(best[1])}  better by {d:.1f}  (frames {em.shape[0]})", flush=True)
os.makedirs("edges", exist_ok=True); json.dump(res, open(f"edges/{rec}.json", "w"))
print(rec, "looked at", len(C), "| another reading fits better:", len(res), f"({time.time() - t_:.0f}s)", flush=True)
