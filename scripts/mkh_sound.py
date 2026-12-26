"""How loud every hundredth of a second of Al-Mukhtasar's episodes is, with the letters (and English words) that were heard, packed small to look at the cuts elsewhere.
  mkh_sound.py <mukhtasar_ar|mukhtasar_en> <outdir>     needs em/<s>.npz (and en/<s>.json) of a listening run"""
import glob, json, os, sys
rec, out = sys.argv[1:3]; sys.argv = ["mkh_sound", "-"]
import numpy as np
sys.path.insert(0, "scripts"); import torch
from align2 import get, decode, greedy, mp3_index
os.makedirs(out, exist_ok=True); D = json.load(open(f"data/{rec}.json")); SR = 16000; H = 160
def loud(x):
    n = len(x) // H; e = (x[:n * H].reshape(n, H) ** 2).mean(1); return np.clip(np.round((10 * np.log10(e + 1e-10) + 100) * 2), 0, 255).astype(np.uint8)
def band(x, lo, hi):
    y = np.zeros_like(x); N = 1 << 20
    for i in range(0, len(x), N - 8000):                       # in blocks that overlap by half a second
        b = x[max(0, i - 4000):i + N]; f = np.fft.rfft(b); q = np.fft.rfftfreq(len(b), 1 / SR); f[(q < lo) | (q > hi)] = 0; c = np.fft.irfft(f, len(b)).astype(np.float32); k = i - max(0, i - 4000); y[i:i + len(c) - k] = c[k:]
    return y
for p in sorted(glob.glob("em/*.npz")):
    s = os.path.basename(p)[:-4]; z = np.load(p); b = get(D[s]["u"]); x = np.asarray(decode(b), np.float32); offs, sr = mp3_index(b); em = torch.from_numpy(z["em"].astype(np.float32)); hyp, hf = greedy(em); hf = np.array(hf, np.int32)
    pr = np.exp(em.numpy()); v = (255 * (1 - pr[:, 0])).round().clip(0, 255).astype(np.uint8) if pr.shape[1] else None
    top = np.array([pr[f].max() for f in hf]); W = json.load(open(f"en/{s}.json")) if os.path.exists(f"en/{s}.json") else []
    same = len(b) == D[s]["sz"]; d = np.diff(offs); true = np.arange(len(offs)) * 1152 / sr
    np.savez_compressed(f"{out}/{s}.npz", db=loud(x), bd=loud(band(x, 250, 3600)), hi=loud(band(x, 3600, 7900)), nb=v, hyp=hyp, hf=hf, hp=(255 * top).astype(np.uint8), en=json.dumps(W), fr=np.unique(d), n=len(offs), sr=sr)
    print(s, "same size" if same else f"SIZE NOW {len(b)}, WAS {D[s]['sz']}", "frames", len(offs), D[s]["frames"], "sr", sr, "decoded", round(len(x) / SR, 2), "dur", D[s]["dur"], "letters", len(hyp), "words", len(W), flush=True)
