"""Hears the first seconds of every ayah of Al-Mukhtasar exactly as it is cut (the old cut and the new one), and for the Arabic one its last seconds too.
  mkh_try.py <rec> <new.json> <out.json> <surahs>"""
import json, sys, time
rec, new, out, surahs = sys.argv[1:5]; sys.argv = ["mkh_try", "-"]; sys.path.insert(0, "scripts")
import numpy as np, torch
from align2 import get, decode, emissions, greedy
O, N = json.load(open(f"data/{rec}.json")), json.load(open(new)); SR = 16000; R = {}
def hear(x): h, f = greedy(emissions(x)); return h
for s in surahs.split(","):
    t = time.time(); x = np.asarray(decode(get(N[s]["u"])), np.float32); r = R[s] = []
    for a, (g, o) in enumerate(zip(N[s]["segs"], O[s]["segs"])):
        def cut(p, q): return np.concatenate([np.zeros(3200, np.float32), x[int(max(0, p) * SR):int(q * SR)], np.zeros(3200, np.float32)])
        n = min(4.0, max(1.0, g[1] - g[0])); r.append([hear(cut(g[0], g[0] + n)), hear(cut(o[0], g[0] + n)), hear(cut(max(g[0], g[1] - 3.5), g[1])) if rec.endswith("ar") else ""])
    print(s, len(r), f"{time.time() - t:.0f}s", flush=True); json.dump(R, open(out, "w"), ensure_ascii=False)
