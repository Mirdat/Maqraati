"""Words inside an ayah that last much too long: the reciter may have gone back a few words there without its being noticed (his pause was full of
echo or of the voices behind him, so it was not a silence). What is heard while such a word lasts is written down; where that is much more than the word,
the whole ayah is read again letter by letter (iadah.py), and the new order of words is kept when it fits the sound clearly better.
  python3 scripts/midcheck.py <rec> [part of parts, such as 0/2]        -> edges/<rec>_<part>.json, for edgemerge.py"""
import json, os, re, sys, time
sys.path.insert(0, "scripts")
import numpy as np
rec, part, sys.argv = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "0/1").split("/"), ["midcheck", "-"]
from align2 import get, decode, emissions, force2, greedy, words, QPC, SR, FPS, LEAD
from edges import events, problems
from iadah import readings
D = json.load(open(f"data/{rec}.json")); AR = re.compile("[\u0621-\u063a\u0641-\u064a\u0671]"); L = lambda w: len(AR.findall(w)) + (3 if "\u0653" in w else 0); GAIN = 15.0
V = []
for s, x in D.items():
    for i, g in enumerate(x["segs"]):
        if not g or not (x.get("w") or [None] * len(x["segs"]))[i]: continue
        E, ws = events(x, i + 1), QPC[int(s) - 1][i]
        if len(ws) != len(x["w"][i]) or any(k < 0 for _, k in E): continue
        V += [(int(s), i + 1, j, E[j + 1][0] - E[j][0], L(ws[E[j][1]])) for j in range(len(E) - 1)]
d, n = np.array([v[3] for v in V]), np.array([v[4] for v in V]); ex = {k: float(np.median(d[n == k]) if (n == k).sum() > 20 else np.median(d) * k / np.median(n)) for k in set(n.tolist())}; mad = float(np.median(np.abs(d - np.array([ex[k] for k in n.tolist()]))))
C = {}
for s, a, j, t, k in V:
    if s % int(part[1]) == int(part[0]) and t > ex[k] + max(1.2, 4 * mad) and t > 1.7 * ex[k] and t > 2.2: C.setdefault((s, a), []).append(j)
print(f"MC {rec} {part}: words {len(V)}, usual length off by {mad:.2f} s, ayahs with a word that lasts too long: {len(C)}", flush=True); last = [None, None]; t_ = time.time(); fix = {}; look = more = done = weak = 0
for (s, a), js in sorted(C.items()):
    e = D[str(s)]; u = (e["fs"][e["f"][a - 1]] if "fs" in e else e)["u"]
    if last[0] != u:
        try: last[:] = [u, decode(get(u))]
        except Exception as ex_: print("  !", s, a, repr(ex_)[:120], flush=True); continue
    x = last[1]; E = events(e, a); W = words(s, a); hit = False
    for j in js:
        t0, t1 = E[j][0] - .1, E[j + 1][0] + .1; h, _ = greedy(emissions(x[int(t0 * SR):int(t1 * SR)])); look += 1
        if len(h) >= len(W[E[j][1]]) + 5: hit = True; break
    if not hit: continue
    more += 1; g0 = e["segs"][a - 1][0]; g1 = (e.get("x") or [0] * 999)[a - 1] or e["segs"][a - 1][1]
    if g1 - g0 > 420: print(f"  ! {s}:{a} too long ({g1 - g0:.0f} s)"); continue
    em = emissions(x[int(max(0, g0 - .1) * SR):int((g1 + .1) * SR)]); o = max(0, g0 - .1); hyp, _ = greedy(em); old = [k for _, k in E]; new, c1, c0 = readings(W, hyp)
    if new == old or sorted(set(new)) != list(range(len(W))): continue
    A, B = force2(em, 0, em.shape[0], [W[k] for k in old]), force2(em, 0, em.shape[0], [W[k] for k in new])
    if not B: continue
    gain = B[2] - A[2] if A else 999; back = [(new[q], new[q + 1]) for q in range(len(new) - 1) if new[q + 1] <= new[q]]
    ws = QPC[s - 1][a - 1]; say = " / ".join(f"{' '.join(ws[max(0, p - 1):p + 1])} -> {' '.join(ws[q:q + 2])}" for p, q in back)
    if gain < GAIN: weak += 1; print(f"MC weak {rec} {s}:{a} +{gain:.0f} {say}", flush=True); continue
    ev = [[round(max(g0, o + f / FPS + LEAD), 2), k] for f, k in zip(B[0], new)]
    for q in range(1, len(ev)): ev[q][0] = max(ev[q][0], ev[q - 1][0])
    seen = {}
    for t, k in ev: seen.setdefault(k, t)
    done += 1; print(f"MC FIX {rec} {s}:{a} +{gain:.0f} was {sum(q <= p for p, q in zip(old, old[1:]))} times back, now {len(back)}: {say}", flush=True)
    fix.setdefault(str(s), {})[str(a)] = {"seg": e["segs"][a - 1], "w": [seen[k] for k in range(len(W))], "r": ev if back else []}
os.makedirs("edges", exist_ok=True); json.dump(fix, open(f"edges/{rec}_{part[0]}.json", "w"), separators=(",", ":"))
print(f"MC {rec} {part}: listened to {look} words, {more} ayahs in full, changed {done}, not sure {weak} ({time.time() - t_:.0f}s)", flush=True)
