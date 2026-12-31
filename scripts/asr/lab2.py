"""Bench for the mistake check: recitations with known mistakes and without, heard by the listener in use (A) and by another one (B). Only the letters' probabilities and the loudness are kept, no sound.
  lab2.py <part> <A.onnx> <B.onnx> <fb.bin> <tokens.json> <out>     parts: retasy:<file> tts:<file> misc ea:<n>/<of>
  Made mistakes (ea): a word of an ayah is taken out and the same reciter's word from another ayah put in, which differs in one letter or vowel mark (kind "x"), or not at all (kind "same")."""
import io, json, os, random, re, subprocess, sys, time, urllib.request, collections
import numpy as np, onnxruntime as ort
part, MA, MB, FB, TOK, OUT = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True); fb = np.fromfile(FB, np.float32).reshape(80, 257); SR = 16000
so = ort.SessionOptions(); so.intra_op_num_threads = 4; SA = ort.InferenceSession(MA, so); SB = ort.InferenceSession(MB, so) if MB != "-" else None
def get(u, n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=240).read()
        except Exception as e:
            if i == n - 1: raise
            time.sleep(3)
def pcm(b): r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], input=b, capture_output=True); return np.frombuffer(r.stdout, np.float32).copy()
W_ = np.zeros(512, np.float32); W_[56:456] = np.hanning(400); I_ = np.arange(512)
def logmel(x):
    x = np.concatenate([x[:1], x[1:] - .97 * x[:-1]]).astype(np.float32); n = len(x) // 160; p = np.pad(x, 256); i = I_[None] + 160 * np.arange(n)[:, None]
    return np.log(np.abs(np.fft.rfft(p[i] * W_, axis=1)) ** 2 @ fb.T + 2 ** -24).T.astype(np.float32)
def hearA(M): m = (M - M.mean(1, keepdims=True)) / (M.std(1, ddof=1, keepdims=True) + 1e-5); return SA.run(None, {"features": m[None].astype(np.float32), "lengths": np.array([m.shape[1]], np.int64)})[0][0]
def hearB(M): return SB.run(None, {"features": M[None], "lengths": np.array([M.shape[1]], np.int64)})[0][0]
def windows(f, M):
    """long recordings: 40 s at a time"""
    T = M.shape[1]
    if T <= 4800: return f(M)
    o = []; HOP, CTX = 3200, 400
    for a in range(0, T, HOP):
        s, e = max(0, a - CTX), min(T, a + HOP + CTX); r = f(M[:, s:e]); o.append(r[(a - s) // 4:(min(T, a + HOP) - s) // 4])
    return np.concatenate(o)
bin_ = open(f"{OUT}/{part.replace(':', '_').replace('/', '-')}.bin", "wb"); meta = []; pos = 0; t0 = time.time(); secs = 0
q8 = lambda lp: np.clip(np.round(-10 * lp), 0, 255).astype(np.uint8)
def keep(name, x, **kw):
    global pos, secs
    if len(x) < 6400: return
    M = logmel(x); r = {"name": name, "sec": round(len(x) / SR, 2), "at": pos}
    for k, f in (("A", hearA), ("B", hearB)):
        if k == "B" and SB is None: continue
        z = q8(windows(f, M)); bin_.write(z.tobytes()); r[k] = list(z.shape); pos += z.size
    e = np.sqrt((x[:len(x) // 640 * 640].reshape(-1, 640) ** 2).mean(1)); z = np.clip(np.round(-4 * np.log2(np.maximum(e, 1e-9))), 0, 255).astype(np.uint8); bin_.write(z.tobytes()); r["e"] = len(z); pos += len(z); secs += r["sec"]
    r.update(kw); meta.append(r)
def done(): bin_.close(); json.dump(meta, open(f"{OUT}/{part.replace(':', '_').replace('/', '-')}.json", "w"), ensure_ascii=False); print(part, len(meta), "recordings", round(secs / 3600, 2), "h", pos / 1e6, "MB", round(time.time() - t0), "s", flush=True)
kind, _, arg = part.partition(":"); rnd = random.Random(7)
if kind in ("retasy", "tts"):
    import pyarrow.parquet as pq
    u = f"https://huggingface.co/datasets/RetaSy/quranic_audio_dataset/resolve/main/data/train-{int(arg):05d}-of-00003.parquet" if kind == "retasy" else f"https://huggingface.co/datasets/IqraEval/Iqra_TTS/resolve/main/data/train-{int(arg):05d}-of-00013.parquet"
    t = pq.read_table(io.BytesIO(get(u))); print(t.schema.names, t.num_rows, flush=True); cols = [c for c in t.schema.names if c != "audio"]; R = list(range(t.num_rows))
    if kind == "retasy": R = [i for i in R if str(t["final_label"][i].as_py()) not in ("None", "not_related_quran")]
    else: rnd.shuffle(R); R = R[:700]
    for i in R:
        try: keep(f"{kind}{arg}_{i}", pcm(t["audio"][i].as_py()["bytes"]), **{c: t[c][i].as_py() for c in cols if c not in ("annotation_metadata", "create_date")})
        except Exception as ex: print("bad", i, repr(ex)[:200])
elif kind == "misc":
    import pyarrow.parquet as pq
    B = "https://huggingface.co/datasets/"
    L = [json.loads(l) for l in get(B + "sobolev210/quran-recitation-errors/resolve/main/metadata.jsonl").decode().splitlines() if l.strip()]; print("sobolev", len(L), {k: str(v)[:80] for k, v in L[0].items()}, flush=True)
    for i, r in enumerate(L):
        try: keep(f"sob_{i}", pcm(get(B + "sobolev210/quran-recitation-errors/resolve/main/" + urllib.request.quote(r["file_name"]))), **{k: v for k, v in r.items() if k != "errors"}, errors={k: v for k, v in (r.get("errors") or {}).items() if v})
        except Exception as ex: print("bad", i, repr(ex)[:200])
    t = pq.read_table(io.BytesIO(get(B + "obadx/qdat_bench/resolve/main/data/train-00000-of-00001.parquet")))
    for i in range(t.num_rows): keep(f"qdat_{i}", pcm(t["audio"][i].as_py()["bytes"]), **{c: t[c][i].as_py() for c in t.schema.names if c not in ("audio", "sifat")})
    for sp in ("train", "test"):
        J = {}
        for l in get(B + f"nurlingo/quran-recitation-events/resolve/main/data/{sp}.jsonl").decode().splitlines(): r = json.loads(l); J[r["case_id"]] = r
        t = pq.read_table(io.BytesIO(get(B + f"nurlingo/quran-recitation-events/resolve/main/audio/{sp}.parquet"))); print("nurlingo", sp, t.schema.names, t.num_rows, flush=True)
        for i in range(t.num_rows):
            r = {c: t[c][i].as_py() for c in t.schema.names}; a = next(v for v in r.values() if isinstance(v, dict) and v.get("bytes")); c = r.get("case_id") or r.get("id"); keep(f"nur_{c}", pcm(a["bytes"]), case=J.get(c))
elif kind == "ea":
    n, of = map(int, arg.split("/")); K = json.load(open(TOK)); Q = K["Q"]; TK = K["K"]          # TK[s][a] = tokens of each word (the listener's letters, without the marks that have no sound)
    REC = ["Husary_128kbps", "Minshawy_Murattal_128kbps", "Alafasy_128kbps", "Abdul_Basit_Murattal_192kbps", "Muhammad_Ayyoub_128kbps", "Fares_Abbad_64kbps", "Nasser_Alqatami_128kbps", "Hani_Rifai_192kbps", "Ghamadi_40kbps", "Abdullaah_3awwaad_Al-Juhaynee_128kbps", "Yasser_Ad-Dussary_128kbps", "Muhsin_Al_Qasim_192kbps", "Ahmed_ibn_Ali_al-Ajamy_128kbps_ketaballah.net", "Hudhaify_128kbps", "Saood_ash-Shuraym_128kbps", "Abu_Bakr_Ash-Shaatree_128kbps", "Maher_AlMuaiqly_64kbps", "Salaah_AbdulRahman_Bukhatir_128kbps", "Ali_Jaber_64kbps", "Akram_AlAlaqimy_128kbps", "Sahl_Yassin_128kbps", "khalefa_al_tunaiji_64kbps", "Khaalid_Abdullaah_al-Qahtaanee_192kbps", "Yaser_Salamah_128kbps"]
    BLK = 62
    def force(lp, C):
        """frames of the letters C on the best way through"""
        T, S = len(lp), len(C); L = np.full(2 * S + 1, BLK); L[1::2] = C; E = lp[:, L]; V = np.full(2 * S + 1, -1e9); V[0] = E[0, 0]; V[1] = E[0, 1]; bp = np.zeros((T, 2 * S + 1), np.int8); skip = np.zeros(2 * S + 1, bool); skip[3::2] = np.array(C[1:]) != np.array(C[:-1])
        for t in range(1, T):
            a = V; b = np.concatenate([[-1e9], V[:-1]]); c = np.where(skip, np.concatenate([[-1e9, -1e9], V[:-2]]), -1e9); m = np.stack([a, b, c]); k = m.argmax(0); V = m[k, np.arange(2 * S + 1)] + E[t]; bp[t] = k
        s = 2 * S if V[2 * S] > V[2 * S - 1] else 2 * S - 1; sc = V[s]; at = np.full(S, -1)
        for t in range(T - 1, -1, -1):
            if s % 2: at[s // 2] = t if at[s // 2] < 0 else at[s // 2]; last = t
            s -= int(bp[t][s])
        # last frame of each letter; and the first
        fi = np.full(S, -1); s = 2 * S if V[2 * S] > V[2 * S - 1] else 2 * S - 1
        for t in range(T - 1, -1, -1):
            if s % 2: fi[s // 2] = t
            s -= int(bp[t][s])
        return fi, at, sc / T
    mem = {}
    def ayah(r, s, a):
        """the sound of an ayah and where its words begin and end (samples)"""
        if (r, s, a) in mem: return mem[r, s, a]
        try: x = pcm(get(f"https://everyayah.com/data/{r}/{s:03d}{a:03d}.mp3", 2))
        except Exception as ex: print(r, s, a, repr(ex)[:80]); mem[r, s, a] = None; return None
        W = TK[s - 1][a - 1]; lp = hearA(logmel(x)); C = [c for w in W for c in w]
        if len(lp) < len(C) or len(x) > 40 * SR: mem[r, s, a] = None; return None
        fi, la, sc = force(lp, C); e = np.sqrt(np.convolve(x ** 2, np.ones(160) / 160, "same"))[::40]; cut = [0]; i = 0
        for w in W[:-1]:
            i += len(w); p, q = la[i - 1] + 1, fi[i]; p0, q0 = int(p * 640) // 40, max(int(p * 640) // 40 + 4, int(q * 640) // 40); g = e[p0:q0] * (1 + .15 * np.abs(np.linspace(-1, 1, q0 - p0))); cut.append((p0 + int(g.argmin())) * 40)
        cut.append(len(x)); mem[r, s, a] = (x, cut, sc); return mem[r, s, a]
    # words that differ in one place only
    CL = {}
    for g in ("ءأؤإئٔ", "اٰٱ", "ىيۦۧ", "وۥ"):
        for c in g:
            if c in K["V"]: CL[K["V"].index(c)] = K["V"].index(g[1])
    def bare(w): return tuple(CL.get(c, c) for c in w)          # spellings of the same sound are the same letter
    where = collections.defaultdict(list); first = lambda w: Q[w[0]][w[1]].split()[w[2]][0]
    for s in range(114):
        for a in range(len(TK[s])):
            W = TK[s][a]; txt = Q[s][a].split(); txt = [t for t in txt if re.search(r"[\u0621-\u064A\u0671]", t)]
            if len(txt) != len(W) or len(W) > 28: continue
            for k in range(1, len(W) - 1):
                if txt[k][0] == "ٱ" or txt[k + 1][0] == "ٱ" or re.search(r"[ًࣰٌࣱٍࣲٖۭٗٞۢ]$|ن[ۡ]?$|م[ۡ]?$", re.sub(r"[ۖۗۘۙۚۛۜا]", "", txt[k])): continue
                if re.search(r"[ًٌٍٖۭٗٞۢ]|ن[ۡ]?$|م[ۡ]?$|ن$", re.sub(r"[ۖۗۘۙۚۛۜا]", "", txt[k - 1])[-2:]): continue
                where[bare(W[k])].append((s, a, k))
    types = [w for w in where if 3 <= len(w) <= 14]; print("words", len(types), flush=True); near = collections.defaultdict(list)
    for w in types:
        for i in range(len(w)): near[w[:i] + (-1,) + w[i + 1:]].append((w, i, "s"))
    pairs = []
    for k, v in near.items():
        for x in range(len(v)):
            for y in range(len(v)):
                if x != y and v[x][1] == v[y][1]: pairs.append((v[x][0], v[y][0], v[x][1]))
    dele = {w: 1 for w in types}
    for w in types:
        for i in range(len(w)):
            z = w[:i] + w[i + 1:]
            if z in dele: pairs.append((w, z, i)); pairs.append((z, w, i))
    VOW = set(K["vow"]); V = K["V"]
    def sort_of(p):
        a, b, i = p
        if len(a) != len(b): t = (a if len(a) > len(b) else b)[i]; return "len" if t not in VOW else "vow+"
        return "vowel-end" if a[i] in VOW and b[i] in VOW and i == len(a) - 1 else "vowel" if a[i] in VOW and b[i] in VOW else "letter" if a[i] not in VOW and b[i] not in VOW else "mix"
    G = collections.defaultdict(list)
    for p in pairs: G[sort_of(p)].append(p)
    NEAR = [{V.index(CL.get(c, c)) if False else CL.get(V.index(c), V.index(c)) for c in g} for g in ("حهخعأ", "سصثش", "تطدض", "ذزظضد", "قكغخ")]      # letters that are taken for one another
    G["near"] = [p for p in G["letter"] if any(p[0][p[2]] in g and p[1][p[2]] in g for g in NEAR)]
    print({k: len(v) for k, v in G.items()}, flush=True); rnd = random.Random(100 + n)
    for ri, r in enumerate(REC):
        if ri % of != n: continue
        got = collections.Counter(); tries = 0; mem.clear()
        want = {"vowel-end": 26, "vowel": 26, "near": 26, "letter": 14, "len": 14, "vow+": 6, "same": 16}
        while tries < 520 and any(got[k] < v for k, v in want.items()):
            tries += 1; g = rnd.choice([k for k, v in want.items() if got[k] < v])
            if g == "same": w = rnd.choice(types); a = b = w; i = -1
            else: a, b, i = rnd.choice(G[g])
            if g == "same" and len(where[a]) < 2: continue
            A1 = [x for x in where[a] if len(TK[x[0]][x[1]]) <= 18]; B1 = where[b]
            if not A1 or not B1: continue
            s, y, k = rnd.choice(A1); s2, y2, k2 = rnd.choice(B1)
            if (s, y, k) == (s2, y2, k2): continue
            X = ayah(r, s + 1, y + 1); D = ayah(r, s2 + 1, y2 + 1)
            if not X or not D or X[2] < -.45 or D[2] < -.45: continue
            x, c, _ = X; d, e, _ = D; w0 = x[c[k]:c[k + 1]]; w1 = d[e[k2]:e[k2 + 1]].copy()
            if len(w1) < 1600 or len(w0) < 1600 or not .4 < len(w1) / len(w0) < 2.5: continue
            w1 *= np.sqrt((w0 ** 2).mean() / max(1e-9, (w1 ** 2).mean())); F = 160; up = np.linspace(0, 1, F, dtype=np.float32); h = x[:c[k]].copy(); z = x[c[k + 1]:].copy()
            if len(h) < F or len(z) < F: continue
            j1 = np.concatenate([h[:-F], h[-F:] * up[::-1] + w1[:F] * up, w1[F:-F], w1[-F:] * up[::-1] + z[:F] * up, z[F:]]); T1 = Q[s2][y2].split(); T1 = [t for t in T1 if re.search(r"[\u0621-\u064A\u0671]", t)]
            keep(f"sp_{ri}_{tries}", j1, s=s + 1, a=y + 1, w=k, kind=g, rec=r, put=T1[k2], at_=[a[i] if 0 <= i < len(a) else None, b[i] if 0 <= i < len(b) else None], i=i); got[g] += 1
        # and the ayahs as they are
        for q, X in list(mem.items())[:60]:
            if X: keep(f"ea_{ri}_{q[1]}_{q[2]}", X[0], s=q[1], a=q[2], rec=r, fit=round(float(X[2]), 3))
        print(r, dict(got), tries, round(time.time() - t0), "s", flush=True)
done()
