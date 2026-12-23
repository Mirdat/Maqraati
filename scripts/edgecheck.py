"""Edges between ayahs where a repeat may have been misread: an ayah that ends with its last words again (it may really be the long
vowel or a first reading of the next ayah), or whose last or first word lasts much too long (a repeat that was not noticed).
Every possible reading of the edge is laid on the sound; where one fits clearly better than the reading in data/<rec>.json, both ayahs
are cut again. The new cuts go to edges/<rec>_<part>.json, and edgemerge.py puts them into the mushaf.
  python3 scripts/edgecheck.py <rec> [part of parts, such as 0/2]"""
import json, os, re, sys, time
sys.path.insert(0, "scripts")
import numpy as np
rec, part, sys.argv = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "0/1").split("/"), ["edgecheck", "-"]
from align2 import get, decode, emissions, force2, greedy, words, mp3_index, QPC, SR, FPS
from edges import events, recut, flat, problems

D = json.load(open(f"data/{rec}.json")); AR = re.compile("[\u0621-\u063a\u0641-\u064a\u0671]"); L = lambda w: len(AR.findall(w)) + (3 if "\u0653" in w else 0)
def suspects():
    out = {}; first, last = [], []
    for s, x in D.items():
        for i, g in enumerate(x["segs"]):
            if not g or not (x.get("w") or [None] * len(x["segs"]))[i]: continue
            E, ws = events(x, i + 1), QPC[int(s) - 1][i]; ks = [k for _, k in E]; N = len(x["w"][i])
            if len(ws) != N: continue
            last.append((int(s), i + 1, g[1] - E[-1][0], L(ws[ks[-1]])))
            if len(E) > 1: first.append((int(s), i + 1, E[1][0] - E[0][0], L(ws[0])))
            if ks[-1] == N - 1 and ks.count(N - 1) > 1: out[(int(s), i + 1)] = "ends with a repeat"
    for V, name in ((last, "long last word"), (first, "long first word")):
        d, n = np.array([v[2] for v in V]), np.array([v[3] for v in V])
        ex = {k: float(np.median(d[n == k]) if (n == k).sum() > 20 else np.median(d) * k / np.median(n)) for k in set(n.tolist())}; mad = np.median(np.abs(d - np.array([ex[k] for k in n.tolist()])))
        for s, a, t, k in V:
            if t > ex[k] + max(1.3, 4.5 * mad) and t > 1.6 * ex[k]:
                key = (s, a) if name == "long last word" else (s, a - 1)
                if key[1] >= 1: out.setdefault(key, name)
    return out

GAIN = 20.0     # how much better (log-likelihood) another reading must fit before the cut is changed
def look(s, a, x, e, win=None):
    """-> the reading of this edge that fits best, or None: {win, read, gain, was, em}. win: look at the same stretch once more"""
    i = a - 1; N = len(e["w"][i])
    nx = i + 1 < len(e["segs"]) and e["segs"][i + 1] and e["w"][i + 1] and ("fs" not in e or e["f"][i + 1] == e["f"][i])
    E1 = events(e, a); E2 = events(e, a + 1) if nx else []; k1 = [k for _, k in E1]; N2 = len(e["w"][i + 1]) if nx else 0
    f = k1.index(N - 1); p = max(0, f - 3); k2 = [k for _, k in E2]
    q = min(len(E2), 4)
    while q < len(E2) and k2[q] != max(k2[:q + 1]): q += 1            # do not stop in the middle of a second reading
    if win: p = next(j for j, v in enumerate(E1) if v[0] >= win[0] - .01); q = sum(v[0] < win[1] for v in E2); f = max(f, p)
    t0, t1 = win or (max(e["segs"][i][0], E1[p][0] - .15), E2[q][0] - .02 if q < len(E2) else (e["segs"][i + 1][1] if nx else e["segs"][i][1]))
    if t1 - t0 > 110: print(f"  ! {s}:{a} too long to look at ({t1 - t0:.0f} s)", flush=True); return None
    now1, now2 = k1[p:], k2[:q]; b1 = k1[p:f + 1]; b2 = list(range(min(N2, max(now2) + 1))) if nx else []
    H = {(tuple(now1), tuple(now2)), (tuple(b1), tuple(now2)), (tuple(b1), tuple(b2))}
    for y in range(1, min(N, 40) + 1): H.add((tuple(b1 + list(range(N - y, N))), tuple(now2))); H.add((tuple(b1 + list(range(N - y, N))), tuple(b2)))
    for z in range(1, min(N2, 45) + 1): H.add((tuple(b1), tuple(list(range(z)) + b2))); H.add((tuple(b1), tuple(list(range(z)) + now2)))
    for j in range(1, len(now2)):
        if now2[j] <= now2[j - 1]:                                          # one more reading before it goes back
            for z in range(1, min(N2, 45) + 1): H.add((tuple(now1), tuple(now2[:j] + list(range(z)) + now2[j:])))
    em = emissions(x[int(t0 * SR):int(t1 * SR)]); W1, W2 = words(s, a), words(s, a + 1) if nx else []; sc, al = {}, {}
    for h in H:
        r = force2(em, 0, em.shape[0], [W1[k] for k in h[0]] + [W2[k] for k in h[1]])
        if r: sc[h] = r[2]; al[h] = r
    if not sc: return None
    h0 = (tuple(now1), tuple(now2)); best = max(sc, key=sc.get); d = sc[best] - sc.get(h0, -1e9)
    # letters that are heard between two words of the best reading, with nothing in the text for them
    st, en, _ = al[best]; hyp, hf = greedy(em); seq = [(a, k) for k in best[0]] + [(a + 1, k) for k in best[1]]; odd = []
    for j in range(1, len(st)):
        z = "".join(c for c, f_ in zip(hyp, hf) if en[j - 1] + 8 < f_ < st[j] - 8)
        if len(z) >= 9: odd.append((st[j] - en[j - 1] > 4 * FPS and seq[j][0] == seq[j - 1][0], f"after {seq[j - 1]} {t0 + en[j - 1] / FPS:.1f}-{t0 + st[j] / FPS:.1f}: {z[:80]}"))
    return {"win": [t0, t1], "read": [[a, list(best[0])]] + ([[a + 1, list(best[1])]] if nx else []), "gain": min(d, 9999) if best != h0 else 0, "was": [now1, now2], "em": em, "odd": odd}

last = [None, None, None]; t_ = time.time(); C = {k: v for k, v in suspects().items() if k[0] % int(part[1]) == int(part[0])}; print(rec, "edges to look at:", len(C), flush=True); fix = {}; n = 0
for (s, a), why in sorted(C.items()):
    e = D[str(s)]; u = (e["fs"][e["f"][a - 1]] if "fs" in e else e)["u"]
    if last[0] != u:
        try: d_ = get(u); last[:] = [u, d_, decode(d_)]
        except Exception as ex: print("  !", s, a, ex, flush=True); continue
    win = None; keep = json.dumps({k: e.get(k) for k in ("segs", "w", "r", "b")}); mine = {}
    for turn in range(4):
        z = look(s, a, last[2], e, win)
        if not z: break
        if z["gain"] > 6: print(f"{'FIX ' if z['gain'] >= GAIN else 'weak'} {rec} {s}:{a} ({why}) +{z['gain']:.0f}  {z['was'][0]}|{z['was'][1]} -> {'|'.join(str(k) for _, k in z['read'])}", flush=True)
        if z["gain"] < GAIN:
            for _, o in z["odd"]: print(f"UNEXPLAINED {rec} {s}:{a} {o}", flush=True)
            if mine and any(b for b, _ in z["odd"]):                       # more was read here than these two ayahs (several ayahs read again): the clean reading in use stays
                old = json.loads(keep); print("     left as it was", flush=True); mine = {}
                for k, v in old.items():
                    if v is None: e.pop(k, None)
                    else: e[k] = v
            break
        win = z["win"]; n += 1; ch = {a: 1, a + 1: 1} if len(z["read"]) > 1 else {a: 1}
        one = [b for b in ch if len(e["w"][b - 1]) == 1 and b == 1 or (s, b) in ((42, 1), (42, 2))]     # the opening letters: only the mark of a repeat is wrong, never the cut
        if one and not any(k != sorted(k) or len(set(k)) < len(k) for _, k in z["read"]):
            for b in one:
                if (e.get("r") or [[]] * 999)[b - 1]: flat(e, b); print(f"     {s}:{b} no repeat", flush=True)
            ch = {b: 1 for b in one}
        else:
            idx = (*mp3_index(last[1]), len(last[1])) if e.get("b") else None
            for l in recut(e, s, *z["win"], z["read"], last[2], idx, em=z["em"]): print("     " + l, flush=True)
        for b in ch: mine[str(b)] = {"seg": e["segs"][b - 1], "w": e["w"][b - 1], "r": (e.get("r") or [[]] * len(e["segs"]))[b - 1] or [], **({"b": e["b"][b - 1]} if e.get("b") else {})}
        if one: break
    if mine: fix.setdefault(str(s), {}).update(mine)
    p_ = problems(e)
    if p_ and str(s) in fix: print(f"  ! {rec} {s} problems {p_}", flush=True)
os.makedirs("edges", exist_ok=True); json.dump(fix, open(f"edges/{rec}_{part[0]}.json", "w"), separators=(",", ":"))
print(rec, "looked at", len(C), "| changed:", n, f"({time.time() - t_:.0f}s)", flush=True)
