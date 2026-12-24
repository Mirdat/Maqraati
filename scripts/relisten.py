"""Listens to whole recordings again with the Quran's own listener (character CTC, the one of the app's Record tab) and keeps, for every file, the letters
with their time (steps of 20 ms, though the listener works in steps of 40), how loud it is (every 20 ms) and where the mp3 frames lie, so that all cuts can be worked out elsewhere without the sound.
  python3 scripts/relisten.py <rec> <part>/<parts>        -> lab/<rec>/<number of the file>.npz
Needs the model: git clone -b asr-model … /tmp/m; cat /tmp/m/model.onnx.* > /tmp/model.onnx"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
import numpy as np, onnxruntime as ort
SR = 16000; V = json.load(open("/tmp/m/vocab.json")); BL = 62; SP = V.index(" ")
fb = np.fromfile("/tmp/m/fb.bin", np.float32).reshape(80, 257)
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2; NET = ort.InferenceSession("/tmp/model.onnx", so)

def is_audio(b):
    return b[:3] == b"ID3" or b[4:8] == b"ftyp" or (len(b) > 1 and b[0] == 0xFF and b[1] & 0xE0 == 0xE0) or b[:4] in (b"OggS", b"RIFF", b"fLaC") or re.search(rb"\xff[\xfa\xfb\xf2\xf3][\x10-\xef]", b[:4096]) is not None
def get(url, tries=6):
    hdr = {"User-Agent": "Mozilla/5.0"}
    if any(q in url for q in ("smart-fingers", "altilawat", "tilawatalharamain")): hdr["Referer"] = "https://tilawatalharamain.com/"; tries = 9
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=300) as r: b = r.read()
            if not is_audio(b): raise ValueError(f"not audio: {len(b)} bytes, starts {b[:50]!r}")
            return b
        except Exception as e:
            print(f"   download try {k + 1}: {repr(e)[:160]}", flush=True)
            if k == tries - 1: raise
            time.sleep(min(120, 5 * 2 ** k))
def decode(data):
    with tempfile.NamedTemporaryFile(suffix=".audio") as f:
        f.write(data); f.flush()
        return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f.name, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
def slower(x, q):
    return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={q}", "-ar", str(SR), "-f", "f32le", "-"], input=x.tobytes(), capture_output=True, check=True).stdout, np.float32).copy()
def mp3_index(data):
    """byte offset of every Layer III frame, and the sample rate (as in align2.py)"""
    pos = 0
    if data[:3] == b"ID3": pos = 10 + ((data[6] & 127) << 21 | (data[7] & 127) << 14 | (data[8] & 127) << 7 | (data[9] & 127)) + (10 if data[5] & 16 else 0)
    BR = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; SRS = [44100, 48000, 32000]; BR2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]
    def hdr(p):
        if p + 4 > len(data): return None
        h = int.from_bytes(data[p:p + 4], "big")
        if (h >> 21) & 0x7FF != 0x7FF or (h >> 19) & 3 not in (3, 2) or (h >> 17) & 3 != 1: return None
        bi, si = (h >> 12) & 15, (h >> 10) & 3
        if bi in (0, 15) or si == 3: return None
        return 144 * (BR2 if (h >> 19) & 3 == 2 else BR)[bi] * 1000 // SRS[si] + ((h >> 9) & 1), SRS[si]
    offs, sr = [], 44100
    while pos < len(data):
        r = hdr(pos)
        if r and (pos + r[0] >= len(data) or hdr(pos + r[0])): offs.append(pos); sr = r[1]; pos += r[0]
        else: pos += 1
    if offs and any(t in data[offs[0]:offs[0] + 200] for t in (b"Xing", b"Info")): offs = offs[1:]
    return offs, sr
W_ = np.zeros(512, np.float32); W_[56:456] = np.hanning(400)
def probs(x):
    y = np.concatenate([x[:1], x[1:] - .97 * x[:-1]]).astype(np.float32); n = len(y) // 160; p = np.pad(y, 256); M = np.empty((80, n), np.float32)
    for a in range(0, n, 2000):
        b = min(n, a + 2000); i = np.arange(512)[None] + 160 * np.arange(a, b)[:, None]; M[:, a:b] = np.log((np.abs(np.fft.rfft(p[i] * W_, axis=1)) ** 2).astype(np.float32) @ fb.T + 2 ** -24).T
    m = ((M - M.mean(1, keepdims=True)) / (M.std(1, ddof=1, keepdims=True) + 1e-5)).astype(np.float32)
    return NET.run(None, {"features": m[None], "lengths": np.array([m.shape[1]], np.int64)})[0][0]
def greedy(lp, a=0, b=None):
    k = lp[a:b].argmax(1); o = np.nonzero((k != BL) & np.concatenate([[True], k[1:] != k[:-1]]))[0]; return [(a + int(t), int(k[t]), float(np.exp(lp[a + t, k[t]]))) for t in o if k[t] != SP]
def hear(x):
    """letters of a long recording: windows of 40 s that overlap by 4 s on each side; then every stretch between two pauses that has a voice but almost no letters
    (the model tends to write a passage once when the reader goes back and says it again) by itself"""
    T = len(x) // 640; HOP, CTX = 32 * 25, 4 * 25; O = []
    for a in range(0, T, HOP):
        s, e = max(0, a - CTX), min(T, a + HOP + CTX)
        if e - s < 10: break
        lp = probs(x[s * 640:min(len(x), e * 640)]); b = min(T, a + HOP, s + len(lp)); O += [(t + s, k, p) for t, k, p in greedy(lp) if a <= t + s < b]
    e = np.sqrt((x[:T * 640].reshape(T, 640) ** 2).mean(1) + 1e-14); out = O; n = 0
    # quiet is judged by the loudness around: 12 s to both sides
    loc = np.array([np.percentile(e[max(0, t - 300):t + 300], 80) for t in range(0, T, 25)]) if T else np.zeros(1); thr = np.interp(np.arange(T), np.arange(0, T, 25), loc) * .16
    seg = []; a = -1; q = 0
    for t in range(T):
        if e[t] >= thr[t]: a = t if a < 0 else a; q = 0
        elif a >= 0:
            q += 1
            if q >= 6: seg.append((a, t - q + 1)); a = -1; q = 0
    if a >= 0: seg.append((a, T))
    fr = np.array([o[0] for o in O])
    for s, b in seg:
        i, j = np.searchsorted(fr, s - 3), np.searchsorted(fr, b + 3); have = j - i
        if b - s < 18 or have >= (b - s) / 25 * 3.4 or b - s > 1100: continue
        p, z = max(0, s - 8), min(T, b + 8); g = [(t + p, k, q_) for t, k, q_ in greedy(probs(x[p * 640:z * 640])) if s - 4 <= t + p < b + 5]
        if len(g) < have + 3: continue
        lo, hi = s - 4, b + 5; out = [o for o in out if not lo <= o[0] < hi] + g; n += 1
    out.sort(); return out, n
def voice(x):
    """every 20 ms: loudness between 250 and 3500 Hz (dB + 100), and how much it sounds like a voice with a pitch (0..200)"""
    y = (x[:len(x) // 2 * 2].reshape(-1, 2)).mean(1); n = len(x) // 320; y = np.pad(y, (80, 400)); w = np.hanning(320).astype(np.float32); ac = np.fft.irfft(np.abs(np.fft.rfft(w, 1024)) ** 2)[:115]; dv, vo = np.zeros(n, np.uint8), np.zeros(n, np.uint8)
    for a in range(0, n, 8000):
        b = min(n, a + 8000); i = np.arange(320)[None] + 160 * np.arange(a, b)[:, None]; S = np.abs(np.fft.rfft(y[i] * w, 512, axis=1)) ** 2
        dv[a:b] = np.clip(np.round(10 * np.log10(S[:, 16:224].sum(1) * 2 / 512 / 120 + 1e-10) + 100), 0, 120)
        S[:, :5] = 0; S[:, 90:] = 0; r = np.fft.irfft(S, axis=1)[:, :115]; vo[a:b] = np.clip(np.round((r[:, 20:] / (r[:, :1] + 1e-12) * ac[0] / ac[20:]).max(1) * 200), 0, 200)
    return dv, vo
def files(rec):
    D = json.load(open(f"data/{rec}.json")); F = {}
    for s in sorted((k for k in D if k.isdigit()), key=int):
        e = D[s]
        for i, g in enumerate(e["segs"]):
            if g: x = e["fs"][e["f"][i]] if "fs" in e else e; F.setdefault(x["u"], [x.get("dur") or 0, []])[1].append((int(s), i + 1))
    return [(u, d, a) for u, (d, a) in F.items()]
if __name__ == "__main__":
    rec, part = sys.argv[1], [int(v) for v in sys.argv[2].split("/")]; F = files(rec); load = [0.0] * part[1]; mine = []
    for k in sorted(range(len(F)), key=lambda k: -F[k][1]):                      # the longest first, each to the part that has least to do
        i = int(np.argmin(load)); load[i] += F[k][1]
        if i == part[0]: mine.append(k)
    os.makedirs(f"lab/{rec}", exist_ok=True); t0 = time.time(); bad = []
    for k in sorted(mine):
        u, d, ay = F[k]
        if os.environ.get("ONLY") and str(ay[0][0]) not in os.environ["ONLY"].split(","): continue
        try:
            t1 = time.time(); b = get(u); x = decode(b); t2 = time.time(); offs, sr = ([], 0) if b[4:8] == b"ftyp" else mp3_index(b); q = float(os.environ.get("SLOW") or 1)
            if q < 1: h, n = hear(slower(x, q)); h = [(t * q, c, p) for t, c, p in h]
            else: h, n = hear(x)
            m = len(x) // 320; dv, vo = voice(x)
            db = np.clip(np.round(10 * np.log10((x[:m * 320].reshape(m, 320) ** 2).mean(1) + 1e-10) + 100), 0, 110).astype(np.uint8); dl = np.diff(np.array(offs, np.int64)) if len(offs) > 1 else np.zeros(0, np.int64)
            np.savez_compressed(f"lab/{rec}/{k}.npz", t=np.array([round(o[0] * 2) for o in h], np.int32), k=np.array([o[1] for o in h], np.uint8), p=np.array([round(o[2] * 255) for o in h], np.uint8), db=db, dv=dv[:m], vo=vo[:m], dl=np.clip(dl, 0, 65535).astype(np.uint16),
                meta=json.dumps({"u": u, "dur": round(len(x) / SR, 3), "sz": len(b), "sr": sr, "o0": offs[0] if offs else -1, "nf": len(offs), "ay": [ay[0], ay[-1]], "again": n, "slow": q}))
            print(f"RL {rec} {k} {ay[0]}-{ay[-1]} {len(x) / SR:.0f}s letters {len(h)}, heard again {n}; {t2 - t1:.0f}s + {time.time() - t2:.0f}s: {''.join(V[o[1]] for o in h[:60])}", flush=True)
        except Exception as ex: bad.append(k); print(f"RL FAILED {rec} {k} {u} {repr(ex)[:200]}", flush=True)
    print(f"RL {rec} {part}: {len(mine)} files, {sum(F[k][1] for k in mine) / 3600:.1f} h in {(time.time() - t0) / 60:.0f} min; failed {bad}", flush=True)
