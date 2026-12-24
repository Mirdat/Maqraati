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
def pauses(dv, lo=75, hi=850, deep=12.0, hold=8):
    """moments (steps of 20 ms) in the pauses of the reader: where it stays quiet for a third of a second, much quieter than just before and after.
    lo, hi: shortest and longest phrase; a longer one is cut where it is quietest, as long as that is a dip at all"""
    sw = np.lib.stride_tricks.sliding_window_view; n = len(dv); e = np.convolve(np.pad(dv.astype(float), 1, mode="edge"), np.ones(3) / 3, "valid"); q = sw(np.pad(e, (hold, hold)), 2 * hold + 1).max(1)
    P = np.pad(e, (100, 100), constant_values=-1); dep = np.minimum(sw(P, 101)[:n].max(1), sw(P, 101)[100:100 + n].max(1)) - q
    Z = np.pad(q, (15, 15), constant_values=999); c = np.nonzero((q <= sw(Z, 31).min(1) + 1e-9) & (dep >= 2.5))[0].tolist(); mid = []; i = 0
    while i < len(c):                                          # of a flat bottom keep the middle
        j = i
        while j + 1 < len(c) and c[j + 1] - c[j] <= 3: j += 1
        mid.append(c[(i + j) // 2]); i = j + 1
    cut = [(0, 99.0), (n, 99.0)]; st = [(0, n)]
    while st:
        a, b = st.pop(); k = [t for t in mid if a + lo <= t <= b - lo]
        if not k: continue
        t = max(k, key=lambda v: dep[v])
        if dep[t] < deep and b - a <= hi: continue
        cut.append((t, float(dep[t]))); st += [(a, t), (t, b)]
    return sorted(cut)
def stretch(x, a, b):
    """letters between two moments (20 ms steps), heard by themselves: [(moment, letter, how sure)]"""
    if b - a < 15: return []
    s = a // 2; e = min(len(x) // 640, (b + 1) // 2)
    return [(2 * (t + s), k, p) for t, k, p in greedy(probs(x[s * 640:e * 640]))]
def hear(x, dv):
    """twice: in long stretches (up to 36 s, cut in pauses), and phrase by phrase. In a long stretch the listener tends to write a passage only once when the reader
    stops, goes back and says it again; by itself every phrase is written as it is read, but short ones are sometimes misheard"""
    c = pauses(dv); long = []; phr = []; i = 0
    for (a, _), (b, _) in zip(c, c[1:]): phr += stretch(x, a, b)
    while i < len(c) - 1:
        j = i + 1
        while j + 1 < len(c) and c[j + 1][0] - c[i][0] <= 1800: j += 1
        if j < len(c) - 1 and j > i + 1:                       # end at the deepest pause of the last third
            k = [m for m in range(i + 1, j + 1) if c[m][0] - c[i][0] >= 1100]; j = max(k, key=lambda m: c[m][1]) if k else j
        long += stretch(x, c[i][0], c[j][0]); i = j
    return long, phr, [t for t, _ in c]
def voice(x):
    """every 20 ms: loudness between 250 and 3500 Hz (dB + 100), and how much it sounds like a voice with a pitch (0..200)"""
    y = (x[:len(x) // 2 * 2].reshape(-1, 2)).mean(1); n = len(x) // 320; y = np.pad(y, (80, 400)); w = np.hanning(320).astype(np.float32); ac = np.fft.irfft(np.abs(np.fft.rfft(w, 1024)) ** 2)[:115]; dv, vo = np.zeros(n, np.uint8), np.zeros(n, np.uint8)
    for a in range(0, n, 8000):
        b = min(n, a + 8000); i = np.arange(320)[None] + 160 * np.arange(a, b)[:, None]; S = np.abs(np.fft.rfft(y[i] * w, 512, axis=1)) ** 2
        dv[a:b] = np.clip(np.round(10 * np.log10(S[:, 16:224].sum(1) * 2 / 512 / 120 + 1e-10) + 100), 0, 120)
        S[:, :5] = 0; S[:, 90:] = 0; r = np.fft.irfft(S, axis=1)[:, :115]; vo[a:b] = np.clip(np.round((r[:, 20:] / (r[:, :1] + 1e-12) * ac[0] / ac[20:]).max(1) * 200), 0, 200)
    return dv, vo
CDN = "https://cdn.mp3quran.net/audio/"
SRC = {"husary": "mahmoud-husary/r1", "husary_mjw": "mahmoud-husary/r2", "husary_mlm": "mahmoud-husary/r6", "minshawi": "muhammad-minshawi/r1", "minshawi_mjw": "muhammad-minshawi/r2", "basit": "https://download.quranicaudio.com/quran/abdul_basit_murattal", "basit_mjw": "abdulbasit-abdulsamad/r1",
       "banna": "mahmoud-banna/r1", "banna_mjw": "mahmoud-banna/r2", "naina": "ahmad-naina/r1", "tunaiji": "khalifa-tunaiji/r1", "afasy": "mishary-alafasy/r1", "sudais": "abdulrahman-sudais/r1", "shuraim": "saud-shuraim/r1", "maher": "maher-muaiqly/r1",
       "ghamdi": "saad-ghamdi/r1", "dosari": "yasser-dosari/r1", "shatri": "abubakr-shatri/r1", "hudhaifi": "ali-hudhaifi/r1", "ayyub_mrt": "muhammad-ayyub/r1"}      # recordings that are not in data/ yet: one file per surah
def files(rec):
    if rec in SRC and not os.path.exists(f"data/{rec}.json"):
        N = [len(x) for x in json.load(open("data/qpc_words.json"))]; return [(f"{'' if '://' in SRC[rec] else CDN}{SRC[rec]}/{s:03d}.mp3", float(sum(len(w) for a in json.load(open("data/qpc_words.json"))[s - 1] for w in a)), [(s, a) for a in range(1, N[s - 1] + 1)]) for s in range(1, 115)]
    D = json.load(open(f"data/{rec}.json")); F = {}
    for s in sorted((k for k in D if k.isdigit()), key=int):
        e = D[s]
        for i, g in enumerate(e["segs"]):
            if g: x = e["fs"][e["f"][i]] if "fs" in e else e; F.setdefault(x["u"], [x.get("dur") or 0, []])[1].append((int(s), i + 1))
    return [(u, d, a) for u, (d, a) in F.items()]
def ask(fn, rec, part):
    """hears given stretches by themselves, and once more with a little of what is around them. fn: {rec: {number of the file: [[from, to], ...]}} (seconds)"""
    Q = json.load(open(fn)).get(rec, {}); F = files(rec); load = [0.0] * part[1]; mine = []; bad = []; t0 = time.time(); os.makedirs(f"lab/{rec}", exist_ok=True)
    for k in sorted((int(k) for k in Q), key=lambda k: -F[k][1]):
        i = int(np.argmin(load)); load[i] += F[k][1]
        if i == part[0]: mine.append(k)
    for k in sorted(mine):
        try:
            x = decode(get(F[k][0])); O = []; T = len(x) // 320; q = float(os.environ.get("SLOW") or 1)
            for i, (a, b) in enumerate(Q[str(k)]):
                for w, m in ((0, 0.0), (1, 1.2)):
                    s, e = max(0, int((a - m) * 50)), min(T, int((b + m) * 50))
                    if e - s < 20: continue
                    y = x[s * 320:e * 320]; g = [(2 * t * q, c, p) for t, c, p in greedy(probs(slower(y, q) if q < 1 else y))]; O += [(i, w, s + round(t), c, p) for t, c, p in g]
            np.savez_compressed(f"lab/{rec}/ask{k}.npz", i=np.array([o[0] for o in O], np.int32), w=np.array([o[1] for o in O], np.uint8), t=np.array([o[2] for o in O], np.int32), k=np.array([o[3] for o in O], np.uint8), p=np.array([round(o[4] * 255) for o in O], np.uint8), q=np.array(Q[str(k)], np.float64))
            print(f"ASK {rec} {k}: {len(Q[str(k)])} stretches, {len(O)} letters", flush=True)
        except Exception as ex: bad.append(k); print(f"ASK FAILED {rec} {k} {repr(ex)[:200]}", flush=True)
    print(f"ASK {rec} {part}: {len(mine)} files in {(time.time() - t0) / 60:.0f} min; failed {bad}", flush=True)
def pieces(fn, rec, part):
    """hears the pieces exactly as they are cut (is a beginning or an end missing?). fn: {rec: {address of the file: [[from, to], ...]}} (seconds)"""
    Q = json.load(open(fn)).get(rec, {}); U = sorted(Q, key=lambda u: -sum(b - a for a, b in Q[u])); load = [0.0] * part[1]; mine = []; bad = []; t0 = time.time(); os.makedirs(f"lab/{rec}", exist_ok=True)
    for u in U:
        i = int(np.argmin(load)); load[i] += sum(b - a for a, b in Q[u]) + 60
        if i == part[0]: mine.append(u)
    out = {}
    for u in mine:
        try:
            x = decode(get(u)); out[u] = []
            for a, b in Q[u]: y = x[int(a * SR):int(b * SR)]; out[u].append([[round(a + t * .04, 2), k] for t, k, _ in greedy(probs(y))] if len(y) > 3200 else [])
            print(f"PIECES {rec} {u[-40:]}: {len(Q[u])}, letters {sum(len(v) for v in out[u])}", flush=True)
        except Exception as ex: bad.append(u); out.pop(u, None); print(f"PIECES FAILED {rec} {u} {repr(ex)[:200]}", flush=True)
    json.dump(out, open(f"lab/{rec}/pieces{part[0]}.json", "w"), separators=(",", ":")); print(f"PIECES {rec} {part}: {len(mine)} files in {(time.time() - t0) / 60:.0f} min; failed {bad}", flush=True)
def frames(rec, part):
    """where the mp3 frames lie, as ffprobe sees them (for files with headers that mp3_index does not follow)"""
    os.makedirs(f"lab/{rec}", exist_ok=True); F = files(rec)
    for k in range(part[0], len(F), part[1]):
        try:
            b = get(F[k][0])
            with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
                f.write(b); f.flush(); t = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "packet=pts_time,pos", "-of", "csv=p=0", f.name], capture_output=True, text=True).stdout.split()
                i = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,bit_rate", "-of", "csv=p=0", f.name], capture_output=True, text=True).stdout.strip()
            q = [x.split(",")[:2] for x in t]; q = [(float(x[0]), int(x[1])) for x in q if len(x) == 2 and x[0] not in ("", "N/A") and x[1] not in ("", "N/A")]
            np.savez_compressed(f"lab/{rec}/frames{k}.npz", t=np.array([x[0] for x in q], np.float32), pos=np.array([x[1] for x in q], np.int64), sz=len(b)); print(f"FRAMES {rec} {k}: {len(q)} packets, {q[-1][0] if q else 0:.1f}s, {i}, first bytes {b[:4].hex()} at {q[0][1] if q else -1}: {b[q[0][1]:q[0][1] + 4].hex() if q else ''}", flush=True)
        except Exception as ex: print(f"FRAMES FAILED {rec} {k} {repr(ex)[:200]}", flush=True)
if __name__ == "__main__" and sys.argv[1] == "--frames": frames(sys.argv[2], [int(v) for v in sys.argv[3].split("/")])
elif __name__ == "__main__" and sys.argv[1] == "--pieces": pieces(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split("/")])
elif __name__ == "__main__" and sys.argv[1] == "--ask": ask(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split("/")])
elif __name__ == "__main__":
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
            m = len(x) // 320; dv, vo = voice(x)
            if q < 1: y = slower(x, q); A, B, C = hear(y, voice(y)[0]); A, B = ([(round(t * q), c, p) for t, c, p in h] for h in (A, B)); C = [round(t * q) for t in C]
            else: A, B, C = hear(x, dv)
            db = np.clip(np.round(10 * np.log10((x[:m * 320].reshape(m, 320) ** 2).mean(1) + 1e-10) + 100), 0, 110).astype(np.uint8); dl = np.diff(np.array(offs, np.int64)) if len(offs) > 1 else np.zeros(0, np.int64)
            col = {n + v: np.array([f(o[i]) for o in h], ty) for n, h in (("a", A), ("b", B)) for v, i, ty, f in (("t", 0, np.int32, int), ("k", 1, np.uint8, int), ("p", 2, np.uint8, lambda w: round(w * 255)))}
            np.savez_compressed(f"lab/{rec}/{k}.npz", **col, cut=np.array(C, np.int32), db=db, dv=dv[:m], vo=vo[:m], dl=np.clip(dl, 0, 65535).astype(np.uint16),
                meta=json.dumps({"u": u, "dur": round(len(x) / SR, 3), "sz": len(b), "sr": sr, "o0": offs[0] if offs else -1, "nf": len(offs), "ay": [ay[0], ay[-1]], "slow": q}))
            print(f"RL {rec} {k} {ay[0]}-{ay[-1]} {len(x) / SR:.0f}s letters {len(A)} and {len(B)} in {len(C) - 1} phrases; {t2 - t1:.0f}s + {time.time() - t2:.0f}s: {''.join(V[o[1]] for o in B[:60])}", flush=True)
        except Exception as ex: bad.append(k); print(f"RL FAILED {rec} {k} {u} {repr(ex)[:200]}", flush=True)
    print(f"RL {rec} {part}: {len(mine)} files, {sum(F[k][1] for k in mine) / 3600:.1f} h in {(time.time() - t0) / 60:.0f} min; failed {bad}", flush=True)
