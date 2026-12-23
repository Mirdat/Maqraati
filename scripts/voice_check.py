"""Is every part of every surah of a recording the same voice? A speaker model on a piece every 20 s of each file;
pieces that do not sound like the reciter are listed with their times, and compared with every other reciter of mp3quran.
  python3 scripts/voice_check.py <address with %03d> <part of his folder's name at mp3quran> [surahs to leave out, 1,2,3]"""
import json, sys, urllib.request
import numpy as np, subprocess, tempfile, torch
from speechbrain.inference.speaker import EncoderClassifier
from concurrent.futures import ThreadPoolExecutor
m = EncoderClassifier.from_hparams("speechbrain/spkrec-ecapa-voxceleb", savedir="/tmp/ecapa"); SR = 16000; NL = [int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if v]
def load(u, rng=None):
    try: b = urllib.request.urlopen(urllib.request.Request(u, headers=dict({"User-Agent": "Mozilla/5.0"}, **({"Range": rng} if rng else {}))), timeout=300).read()
    except Exception as e: print("!", u, e); return np.zeros(0, np.float32)
    with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
        f.write(b); f.flush(); return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "quiet", "-i", f.name, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).copy()
@torch.inference_mode()
def pieces(x, step=20, L=8):
    st = list(range(0, max(1, len(x) - L * SR), step * SR)); E = []
    for k in range(0, len(st), 16):
        B = np.stack([np.pad(x[a:a + L * SR], (0, max(0, L * SR - len(x[a:a + L * SR])))) for a in st[k:k + 16]]); E.append(m.encode_batch(torch.from_numpy(B))[:, 0].numpy())
    E = np.concatenate(E); return np.array(st) / SR, E / np.linalg.norm(E, axis=1, keepdims=True)
G = sys.argv[1]; L = [s for s in range(1, 115) if s not in NL]; P = {}
for s in L:
    x = load(G % s)
    if len(x) > 3 * SR: P[s] = pieces(x)
C = np.concatenate([e for _, e in P.values()]); c = C.mean(0); c /= np.linalg.norm(c)
for _ in range(3): d = C @ c; c = C[d > np.percentile(d, 30)].mean(0); c /= np.linalg.norm(c)
d = C @ c; print("PIECES", len(C), "likeness percentiles 1/5/10/50", np.percentile(d, [1, 5, 10, 50]).round(2)); odd = {}
for s, (t, e) in P.items():
    v = e @ c; w = np.convolve(v, np.ones(3) / 3, "same") if len(v) > 4 else v; bad = [int(a) for a, z in zip(t, w) if z < .42]
    if bad or np.median(v) < .6: odd[s] = bad; print(f"ODD {s}: median {np.median(v):.2f}, {len(bad)} of {len(v)} pieces unlike him, at {bad[:30]}")
print("surahs with pieces unlike him:", {s: f"{len(b)}/{len(P[s][0])}" for s, b in odd.items()})
j = json.load(urllib.request.urlopen(urllib.request.Request("https://mp3quran.net/api/v3/reciters?language=ar", headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["reciters"]; O = {}
for r in j:
    q = r["moshaf"][0]; S = [int(v) for v in q["surah_list"].split(",") if v]
    if sys.argv[2] not in q["server"]: O[r["name"]] = [q["server"] + f"{s:03d}.mp3" for s in S if s in (36, 67, 18, 50, 55, 19, 32)][:2]
def voice(kv):
    return kv[0], [x for x in (load(u, "bytes=0-1200000") for u in kv[1]) if len(x) > 20 * SR]
V = {}
with ThreadPoolExecutor(8) as ex:
    for n, xs in ex.map(voice, O.items()):
        if xs: v = np.concatenate([pieces(x[3 * SR:], 6)[1][:12] for x in xs]).mean(0); V[n] = v / np.linalg.norm(v)
print(len(V), "other reciters of mp3quran"); N = list(V); M = np.array([V[n] for n in N])
for s in odd:
    t, e = P[s]; v = e @ c; k = v < .5
    if k.sum() < 2: continue
    q = e[k].mean(0); q /= np.linalg.norm(q); r = M @ q; o = np.argsort(-r)[:5]; print(f"WHO {s}: {int(k.sum())} pieces, to him {float(q @ c):.2f}; nearest", [(N[i], round(float(r[i]), 2)) for i in o], flush=True)
