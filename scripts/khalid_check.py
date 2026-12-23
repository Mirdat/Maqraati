"""Khalid bin Ali Al-Ghamdi: is every file at mp3quran his voice, and which surah do way2quran's files really hold?"""
import json, re, sys, urllib.request
sys.argv = ["khalid", "-"]; sys.path.insert(0, "scripts")
import numpy as np
from align2 import get, decode, emissions, greedy, words, QPC, SR
import edlib
from resemblyzer import VoiceEncoder, preprocess_wav
enc = VoiceEncoder("cpu", verbose=False); not_listed = {38, 44, 48, 56, 72, 74, 78, 79, 81, 84, 96, 100}
def part(u, lim):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes=0-{lim}"}), timeout=120); return decode(r.read())
V, H = {}, {}
for s in range(1, 115):
    try:
        x = part(f"https://cdn.mp3quran.net/audio/khalid-ghamdi/r1/{s:03d}.mp3", 1_600_000); y = x[SR * 3:SR * 75] if len(x) > SR * 12 else x
        V[s] = enc.embed_utterance(preprocess_wav(y, source_sr=SR)); H[s] = greedy(emissions(x[:SR * 45]))[0]
    except Exception as e: print(s, "!", e)
base = [s for s in V if s not in not_listed]; C = np.mean([V[s] for s in base], 0); C /= np.linalg.norm(C)
for _ in range(2):                                   # the voice most files share
    d = {s: float(V[s] @ C) for s in base}; keep = [s for s in base if d[s] > np.percentile(list(d.values()), 20)]; C = np.mean([V[s] for s in keep], 0); C /= np.linalg.norm(C)
d = {s: round(float(V[s] @ C), 3) for s in V}; print("VOICE likeness, all:", d); print("VOICE lowest:", sorted(d.items(), key=lambda v: v[1])[:25]); print("VOICE of the 12 that mp3quran does not list:", {s: d.get(s) for s in sorted(not_listed)}, "median of the rest", np.median([d[s] for s in base]))
S = ["".join(w for a in range(1, len(QPC[s - 1]) + 1) for w in words(s, a)) for s in range(1, 115)]
def which(h):
    h = h[:220]; r = [(edlib.align(h, t[:700], mode="HW", task="distance")["editDistance"] / max(1, len(h)), k + 1) for k, t in enumerate(S)]; r.sort(); return r[0], r[1]
for s in range(1, 115):
    try:
        x = part(f"https://media.way2quran.com/khaled-bin-ali-al-ghamdi/hafs-an-asim/{s:03d}.mp3", 260_000 if s < 103 else 900_000); h = greedy(emissions(x[:SR * 50]))[0]; a, b = which(h[len(h) // 4:]); m = which(H[s][len(H[s]) // 4:])[0] if s in H else None
        v = float(enc.embed_utterance(preprocess_wav(x[SR * 3:SR * 60] if len(x) > SR * 12 else x, source_sr=SR)) @ C); print(f"FILE {s:3d}: way2quran holds surah {a[1]:3d} (off {a[0]:.2f}, next {b[1]} {b[0]:.2f}), voice {v:.2f} {'' if a[1] == s else '<<<<'} | mp3quran holds {m and m[1]} (off {m and round(m[0], 2)})", flush=True)
    except Exception as e: print(f"FILE {s}: !", e, flush=True)
