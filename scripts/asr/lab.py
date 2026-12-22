"""Runs the listener over test recitations and keeps only its letter probabilities (no audio) for calibrating the word check.
  python3 lab.py model.onnx fb.bin vocab.json out_dir"""
import io, json, os, random, subprocess, sys, urllib.request, numpy as np, onnxruntime as ort
model, fbp, vp, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True)
V = json.load(open(vp)); fb = np.fromfile(fbp, np.float32).reshape(80, 257)
S = ort.InferenceSession(model)
def pcm(b):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], input=b, capture_output=True); return np.frombuffer(r.stdout, np.float32).copy()
def mel(x):
    x = np.concatenate([x[:1], x[1:] - .97 * x[:-1]]).astype(np.float32); n = len(x) // 160; p = np.pad(x, 256)
    w = np.zeros(512, np.float32); w[56:456] = np.hanning(400); i = np.arange(512)[None] + 160 * np.arange(n)[:, None]
    P = np.abs(np.fft.rfft(p[i] * w, axis=1)) ** 2; M = np.log(P @ fb.T + 2 ** -24).T
    return ((M - M.mean(1, keepdims=True)) / (M.std(1, ddof=1, keepdims=True) + 1e-5)).astype(np.float32)
def run(x):
    m = mel(x); lp = S.run(None, {"features": m[None], "lengths": np.array([m.shape[1]], np.int64)})[0][0]; return lp
def greedy(lp):
    b = lp.argmax(1); return "".join(V[k] for j, k in enumerate(b) if k != 62 and (j == 0 or b[j - 1] != k))
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
T = {}
try:
    d = json.loads(get("https://api.alquran.cloud/v1/quran/quran-uthmani"))["data"]["surahs"]; T = {s["number"]: [a["text"] for a in s["ayahs"]] for s in d}; json.dump(T, open(f"{out}/tanzil.json", "w"), ensure_ascii=False)
except Exception as e: print("tanzil failed", e)
meta = []; random.seed(5); N = {s: len(T[s]) for s in T}
def keep(name, x, **kw):
    if len(x) < 8000: return
    lp = run(x); np.save(f"{out}/{name}.npy", lp.astype(np.float16)); rms = np.sqrt((x[:len(x) // 640 * 640].reshape(-1, 640) ** 2).mean(1)); np.save(f"{out}/{name}_e.npy", rms.astype(np.float16))
    h = greedy(lp); meta.append(dict(name=name, sec=round(len(x) / 16000, 2), hyp=h, **kw)); print(name, kw, round(len(x) / 16000, 1), h[:160], flush=True)
picks = [(1, a) for a in range(1, 8)] + [(24, 64), (24, 35), (24, 11), (2, 255), (2, 282), (112, 1), (112, 4), (114, 4), (36, 1), (2, 1)]
while len(picks) < 60:
    s = random.randint(2, 114); picks.append((s, random.randint(1, N[s])))
for r in ["Husary_128kbps", "Fares_Abbad_64kbps", "Nasser_Alqatami_128kbps", "Hani_Rifai_192kbps"]:
    for s, a in picks[:60 if r.startswith("Fares") else 40]:
        try: keep(f"ea_{r.split('_')[0]}_{s}_{a}", pcm(get(f"https://everyayah.com/data/{r}/{s:03d}{a:03d}.mp3")), s=s, a=a, rec=r)
        except Exception as e: print(r, s, a, "failed", e)
json.dump(meta, open(f"{out}/meta.json", "w"), ensure_ascii=False)
try:   # learners' recitations, labelled by listeners
    import pyarrow.parquet as pq
    idx = json.loads(get("https://datasets-server.huggingface.co/parquet?dataset=RetaSy/quranic_audio_dataset")); fs = idx["parquet_files"]; print([(f["split"], f["size"]) for f in fs])
    n = 0
    for f in fs[:2]:
        t = pq.read_table(io.BytesIO(get(f["url"]))); print(t.schema.names, t.num_rows)
        rows = list(range(t.num_rows)); random.shuffle(rows); cols = [c for c in t.schema.names if c.lower() != "audio"]; ac = [c for c in t.schema.names if c.lower() == "audio"][0]
        for i in rows[:350]:
            r = {c: str(t[c][i].as_py()) for c in cols}; b = t[ac][i].as_py()["bytes"]
            try: keep(f"rs_{n}", pcm(b), **r); n += 1
            except Exception as e: print("bad", e)
except Exception as e: print("learners failed", repr(e))
json.dump(meta, open(f"{out}/meta.json", "w"), ensure_ascii=False); print("kept", len(meta))
