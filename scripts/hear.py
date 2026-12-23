"""what the model hears in a file, letters second by second, also when the mushaf has no timings for it yet.  hear.py <rec or url> <surah> t0-t1 [t0-t1 ...]"""
import sys
rec, s, rng, sys.argv = sys.argv[1], int(sys.argv[2]), sys.argv[3:], ["hear", "-"]
sys.path.insert(0, "scripts")
import numpy as np
from align2 import get, decode, emissions, greedy, rms_frames, src_surah, SR, FPS
u = rec if rec.startswith("http") else src_surah(rec, s)[0]; x = decode(get(u)); print("==", rec, s, u, f"{len(x) / SR:.1f}s")
for r in rng:
    t0, t1 = map(float, r.split("-")); xp = x[int(t0 * SR):int(min(t1, len(x) / SR) * SR)]; hyp, hf = greedy(emissions(xp)); rms = rms_frames(xp); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    print("--", r)
    for k in range(int(len(xp) / SR) + 1):
        q = rms[int(k * FPS):int((k + 1) * FPS)]; print(f"  {t0 + k:7.1f} quiet {np.mean(q < thr) if len(q) else 0:.1f}  " + "".join(c for c, f in zip(hyp, hf) if k <= f / FPS < k + 1), flush=True)
