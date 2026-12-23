"""what the model hears between two times of a finished mushaf, letters second by second. argument: rec:surah:t0-t1,..."""
import sys, json
sys.path.insert(0, "scripts")
import numpy as np
from align2 import get, decode, emissions, greedy, rms_frames, SR, FPS

last, x = None, None
for spec in sys.argv[1].split(","):
    rec, s, rng = spec.split(":")
    t0, t1 = map(float, rng.split("-"))
    u = json.load(open(f"data/{rec}.json"))[s]["u"]
    if u != last:
        last, x = u, decode(get(u))
    t1 = min(t1, len(x) / SR)
    xp = x[int(t0 * SR):int(t1 * SR)]
    hyp, hf = greedy(emissions(xp))
    rms = rms_frames(xp)
    thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    print(f"== {rec} {s} {t0}-{t1:.1f} (file {len(x) / SR:.1f}s)", flush=True)
    for k in range(int(t1 - t0) + 1):
        q = rms[int(k * FPS):int((k + 1) * FPS)]
        print(f"  {t0 + k:7.1f} quiet {np.mean(q < thr) if len(q) else 0:.1f}  " + "".join(c for c, f in zip(hyp, hf) if k <= f / FPS < k + 1), flush=True)
