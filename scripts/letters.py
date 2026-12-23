"""each letter the model hears, with its time, and the quiet places.  letters.py <rec|url> <surah> t0-t1 [t0-t1 ...]"""
import sys
rec, s, rng, sys.argv = sys.argv[1], int(sys.argv[2]), sys.argv[3:], ["letters", "-"]
sys.path.insert(0, "scripts")
import numpy as np
from align2 import get, decode, emissions, greedy, rms_frames, src_surah, SR, FPS
u = rec if rec.startswith("http") else src_surah(rec, s)[0]; x = decode(get(u)); print("==", rec, s, u, f"{len(x) / SR:.1f}s")
for r in rng:
    t0, t1 = map(float, r.split("-")); xp = x[int(t0 * SR):int(min(t1, len(x) / SR) * SR)]; hyp, hf = greedy(emissions(xp)); rms = rms_frames(xp); m = np.convolve(rms, np.ones(3) / 3, "same")
    print("--", r); print("  ", " ".join(f"{c}{t0 + f / FPS:.2f}" for c, f in zip(hyp, hf)))
    lv = np.percentile(m, 90) or 1; print("   loudness every 0.1 s (0-9):", "".join(str(min(9, int(9 * m[i:i + 5].mean() / lv))) for i in range(0, len(m), 5)))
