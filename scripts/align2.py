"""Maqra'ati aligner v2: listens to a recitation and finds where every ayah and every word is.

  python3 scripts/align2.py surah <rec> <tag> <surahs>   full-surah files  -> data/parts/<rec>__<tag>.json
  python3 scripts/align2.py ayah  <rec> <tag> <surahs>   one file per ayah -> data/parts/<rec>__<tag>.json
  python3 scripts/align2.py calib <ref-reciter-id> <surahs>   compare with quran.com's word timings

Words follow the Madinah mushaf (QPC) word division, the same words the app draws, spelled in standard
(imla'i) Arabic so the speech model (wav2vec2, Arabic) recognises them.  Steps for a full surah:
  1. the model turns the audio into letter probabilities (50 per second, overlapping windows);
  2. the letters it heard are matched to the whole surah text (edlib) -> rough place of every ayah;
  3. each ayah is force-aligned (CTC) inside a window around that place -> exact word starts;
  4. ayah start/end come from the first/last word and from where the voice actually stops.
For VBR files without a seek table (way2quran) the byte range of each ayah is stored too, so the app
can play every ayah as its own small file instead of seeking (Chrome seeks such files wrongly)."""
import collections, html, json, os, re, subprocess, sys, time, urllib.request, concurrent.futures as cf
import numpy as np, torch, torchaudio, edlib
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

MODE = sys.argv[1]
SR, FPS = 16000, 50.0
QUANT = os.environ.get("QUANT", "1") == "1"
LEAD = float(os.environ.get("LEAD", "-0.12"))  # CTC places a word ~0.12 s after it really starts (calibrated on quran.com timings)
MODEL = "jonatasgrosman/wav2vec2-large-xlsr-53-arabic"
torch.set_num_threads(os.cpu_count() or 2)
proc = Wav2Vec2Processor.from_pretrained(MODEL)
model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()
if QUANT: model = torch.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
vocab = proc.tokenizer.get_vocab(); inv = {v: k for k, v in vocab.items()}
BLANK = proc.tokenizer.pad_token_id; SEP = vocab.get("|")
print("vocab:", "".join(sorted(k for k in vocab if len(k) == 1)), "blank", BLANK, "quant", QUANT, flush=True)

QPC = json.load(open("data/qpc_words.json"))
STRIP = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640\u200b-\u200f]")
MAP = {"ٱ": "ا", "أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه", "ء": "ا"}
def norm(t):
    t = STRIP.sub("", html.unescape(t)); out = []
    for ch in t:
        if ch in vocab and ch not in (" ", "|"): out.append(ch)
        elif MAP.get(ch) in vocab: out.append(MAP[ch])
    return "".join(out)
# the opening letters (al-huruf al-muqatta'at) are read by their names: alif lam mim ... - align them as heard
SPELL = {"الم": "الف لام ميم", "المص": "الف لام ميم صاد", "الر": "الف لام را", "المر": "الف لام ميم را",
         "كهيعص": "كاف ها يا عين صاد", "طه": "طا ها", "طسم": "طا سين ميم", "طس": "طا سين", "يس": "يا سين", "ص": "صاد",
         "حم": "حا ميم", "عسق": "عين سين قاف", "ق": "قاف", "ن": "نون"}
def words(s, a):
    w = [norm(x) for x in QPC[s - 1][a - 1]]
    if (a == 1 or (s == 42 and a == 2)) and w and w[0] in SPELL: w[0] = norm(SPELL[w[0]].replace(" ", ""))
    return w
BASMALA = [norm(w) for w in QPC[0][0]]

def is_audio(b):
    return b[:3] == b"ID3" or b[4:8] == b"ftyp" or (len(b) > 1 and b[0] == 0xFF and b[1] & 0xE0 == 0xE0) or b[:4] in (b"OggS", b"RIFF", b"fLaC") \
        or re.search(rb"\xff[\xfa\xfb\xf2\xf3][\x10-\xef]", b[:4096]) is not None      # an mp3 that was cut out of a longer one: it starts inside a frame

def get(url, tries=4):
    audio = re.search(r"\.(mp3|m4a|aac|ogg)$", url.lower()) is not None
    hdr = {"User-Agent": "Mozilla/5.0"}
    if "smart-fingers" in url or "altilawat" in url or "tilawatalharamain" in url: hdr["Referer"] = "https://tilawatalharamain.com/"; tries = max(tries, 8)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=300) as r:
                b = r.read(); ct = r.headers.get("Content-Type")
            if audio and not is_audio(b):
                raise ValueError(f"not audio: {len(b)} bytes, {ct}, starts {b[:60]!r}")
            return b
        except Exception as e:
            print(f"   download try {k + 1}: {e}", flush=True)
            if k == tries - 1: raise
            time.sleep(min(120, 5 * 2 ** k))
def decode(data, secs=None):
    """decode from a file, not a pipe: m4a/mp4 files need to be seekable (secs: only the first secs seconds)"""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".audio") as f:
        f.write(data); f.flush()
        lim = ["-t", f"{secs:.2f}"] if secs else []
        x = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f.name, "-map", "0:a:0"] + lim + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                         capture_output=True, check=True).stdout, np.float32).copy()
    if len(x) < SR // 2: raise ValueError("decoded audio is empty")
    return x

def onnx():
    """the same model in ONNX Runtime, its large matrices in 8 bits: half as fast again on the runners"""
    global model
    import onnxruntime as ort; from onnxruntime.quantization import quantize_dynamic, QuantType
    m = Wav2Vec2ForCTC.from_pretrained(MODEL, attn_implementation="eager").eval()
    class W(torch.nn.Module):
        def __init__(s): super().__init__(); s.m = m
        def forward(s, v): return s.m(v).logits
    class R:
        def __init__(s, l): s.logits = l
    with torch.inference_mode(): torch.onnx.export(W(), torch.randn(1, SR * 20), "m.onnx", input_names=["v"], output_names=["l"], dynamic_axes={"v": {1: "t"}, "l": {1: "f"}}, opset_version=17, do_constant_folding=True)
    quantize_dynamic("m.onnx", "q.onnx", weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul"]); os.remove("m.onnx"); o = ort.SessionOptions(); o.intra_op_num_threads = os.cpu_count() or 2
    q = ort.InferenceSession("q.onnx", o, providers=["CPUExecutionProvider"]); model = lambda v: R(torch.from_numpy(q.run(None, {"v": v.numpy()})[0])); print("onnx", flush=True)

@torch.inference_mode()
def emissions(x, hop=20, ctx=5):
    """log-probabilities, FPS frames per second; 30 s windows (hop + 2 ctx) that overlap by 5 s on each side"""
    T = max(1, int(round(len(x) / SR * FPS))); out = torch.empty(T, len(vocab)); hop, ctx = hop * SR, ctx * SR; start = 0
    while start < len(x):
        a, b = max(0, start - ctx), min(len(x), start + hop + ctx)
        seg = x[a:b]
        if len(seg) < 800: seg = np.pad(seg, (0, 800 - len(seg)))
        lp = torch.log_softmax(model(proc(seg, sampling_rate=SR, return_tensors="pt").input_values).logits[0], -1)
        f0 = int(round(start / SR * FPS)); f1 = min(T, int(round(min(len(x), start + hop) / SR * FPS))); k0 = f0 - int(round(a / SR * FPS))
        take = lp[k0:k0 + (f1 - f0)]
        if take.shape[0] == 0 and f1 > f0: take = lp[-1:]          # last sliver of audio shorter than one frame
        if take.shape[0] < f1 - f0: take = torch.cat([take, take[-1:].repeat(f1 - f0 - take.shape[0], 1)])
        out[f0:f1] = take; start += hop
    return out

LETTERS = set(c for c in vocab if len(c) == 1 and "\u0621" <= c <= "\u064A")
def greedy(em):
    """letters the model heard (its vowel marks are left out: the reference has none) and their frames"""
    ids = em.argmax(-1).tolist(); chars, frames, prev = [], [], None
    for f, i in enumerate(ids):
        if i != prev and i != BLANK and i != SEP:
            c = inv[i]
            if c in LETTERS: chars.append(c); frames.append(f)
            elif c in MAP and MAP[c] in LETTERS: chars.append(MAP[c]); frames.append(f)
        prev = i
    return "".join(chars), frames

def force(em, f0, f1, wl):
    """CTC forced alignment of words wl (normalised strings, '' allowed) in frames [f0,f1). -> starts, ends, score"""
    idx = [i for i, w in enumerate(wl) if w]; toks = [vocab[c] for i in idx for c in wl[i]]; own = [i for i in idx for _ in wl[i]]
    if not toks: return None
    rep = sum(1 for i in range(1, len(toks)) if toks[i] == toks[i - 1])
    if f1 - f0 < len(toks) + rep + 1: return None
    ali, sc = torchaudio.functional.forced_align(em[f0:f1].unsqueeze(0), torch.tensor([toks], dtype=torch.int32), blank=BLANK)
    spans = torchaudio.functional.merge_tokens(ali[0], sc[0].exp(), blank=BLANK)
    if len(spans) != len(toks): return None
    st, en = [None] * len(wl), [None] * len(wl)
    for sp, wi in zip(spans, own):
        if st[wi] is None: st[wi] = f0 + sp.start
        en[wi] = f0 + sp.end
    for i in range(len(wl)):  # words with no letters (the sajda sign): right after the word before
        if st[i] is None:
            p = next((j for j in range(i - 1, -1, -1) if en[j] is not None), None)
            st[i] = en[p] if p is not None else f0; en[i] = st[i]
    return st, en, float(np.mean([s.score for s in spans]))

def rms_frames(x):
    hop = SR // 50; n = len(x) // hop
    return np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12) if n else np.zeros(1)

QMIN = 15  # frames of quiet (0.3 s) that count as a pause (waqf) inside an ayah

def voiced_chunks(rms, thr, f0, f1, qmin=QMIN):
    """stretches of voice in frames [f0,f1) separated by pauses of at least qmin frames"""
    f0 = max(0, int(f0)); f1 = min(len(rms), int(f1))
    if f1 - f0 < 10: return []
    v = rms[f0:f1] > thr; n = len(v); out = []; i = 0
    while i < n:
        if not v[i]: i += 1; continue
        j = i; last = i
        while j < n:
            if v[j]: last = j; j += 1; continue
            k = j
            while k < n and not v[k]: k += 1
            if k - j >= qmin or k >= n: break
            j = k
        out.append((f0 + i, f0 + last + 1)); i = max(j, last + 1)
    return [c for c in out if c[1] - c[0] >= 8]

REP_PEN = float(os.environ.get("REP_PEN", "10"))   # nats a repeat must win by over reading straight on
REP_PEN1 = float(os.environ.get("REP_PEN1", "25"))  # ... when it starts again at the very word it stopped on (an echo, "amin" and
                                                    # breath noises look like that; a real one-word i'adah is rare)
GARB = float(os.environ.get("GARB", "-1.2"))        # log-prob per frame of a piece that reads none of this ayah's words
REP_STATS = {"chunks": 0, "garbage": 0, "repeats": 0, "frame_scores": []}

def span_scores(e, lab, allow2, off, starts):
    """CTC Viterbi of the frames e (F x vocab, log-probs) against the ayah's letters, one row per start word.
    V[p, s]: best log-prob of reading from word starts[p] up to CTC state s (even = blank, odd = letter)."""
    F, S = e.shape[0], len(lab); E = e[:, lab]; P = len(starts); NEG = np.float32(-np.inf)
    V = np.full((P, S), NEG, np.float32); rows = np.arange(P); s0 = 2 * off[starts]
    V[rows, s0] = E[0, s0]; ok = s0 + 1 < S; V[rows[ok], s0[ok] + 1] = E[0, s0[ok] + 1]
    b = np.empty_like(V); c = np.empty_like(V); mask2 = ~allow2
    for t in range(1, F):
        b[:, 0] = NEG; b[:, 1:] = V[:, :-1]
        c[:, :2] = NEG; c[:, 2:] = V[:, :-2]; c[:, mask2] = NEG
        np.maximum(V, b, out=V); np.maximum(V, c, out=V); V += E[t]
    return V

def refine_repeats(em, rms, thr, W, f0, f1, skip=(), always=False, garb=None, qmin=QMIN):
    """Waqf inside an ayah: after a waqf hasan or kafi the reciter often goes back a few words (i'adah), or reads the
    whole ayah again. The ayah's audio is split at its pauses (>= 0.3 s). Every piece is scored (CTC log-likelihood)
    against every stretch of the ayah's words it could be reading; one dynamic programme over the pieces then picks
    the reading that explains the audio best, where a piece either goes on from the next unread word, goes back
    (a repeat, which must win by REP_PEN nats), or is not part of the ayah at all (a cough, "amin", a takbir).
    Words are never skipped. Returns (events [(frame, word)], last frame) or None when nothing was repeated."""
    ch = [c for c in voiced_chunks(rms, thr, f0, f1, qmin) if not any(a <= (c[0] + c[1]) / 2 <= b for a, b in skip)]
    if len(ch) < (1 if always else 2): return None
    n = len(W); off = np.cumsum([0] + [len(w) for w in W]); L = int(off[-1])
    if L == 0: return None
    toks = [vocab[c] for w in W for c in w]
    lab = np.full(2 * L + 1, BLANK, np.int64); lab[1::2] = toks
    allow2 = np.zeros(2 * L + 1, bool)
    for k in range(1, L): allow2[2 * k + 1] = toks[k] != toks[k - 1]
    endk = off[1:]                                   # letters read when word j is finished
    NEG = -np.inf; best = np.full(n + 1, NEG); best[0] = 0.0   # best[jp + 1]: last piece ended at word jp (-1: none yet)
    backs = []; Tn = em.shape[0]
    for c0, c1 in ch:
        a0, a1 = max(0, c0 - 4), min(Tn, c1 + 4); F = a1 - a0
        e = em[a0:a1].numpy(); fin = np.nonzero(np.isfinite(best))[0]
        starts = np.arange(0, min(n, int(fin.max()) + 1))     # a piece may start at most one word past the furthest read
        V = span_scores(e, lab, allow2, off, starts)
        SC = np.full((len(starts), n), NEG)
        for p, i in enumerate(starts):
            for j in range(i, n):
                k = endk[j] - off[i]
                if k < 1: continue
                SC[p, j] = max(V[p, 2 * endk[j] - 1], V[p, 2 * endk[j]])
        cont = best[starts]                                   # jp = i - 1
        suf = np.maximum.accumulate(best[::-1])[::-1]; sufarg = np.zeros(n + 2, int); m = NEG; am = n
        for x in range(n, -1, -1):
            if best[x] >= m: m, am = best[x], x
            sufarg[x] = am
        same = best[starts + 1] - REP_PEN1                     # jp = i: starts again at the word it stopped on
        rep = np.array([suf[i + 2] if i + 2 <= n else NEG for i in starts]) - REP_PEN   # jp > i: goes back further
        repjp = np.array([sufarg[i + 2] - 1 if i + 2 <= n else -2 for i in starts])
        rep, repjp = np.where(same > rep, same, rep), np.where(same > rep, starts, repjp)
        pred = np.maximum(cont, rep); predjp = np.where(cont >= rep, starts - 1, repjp)
        M = pred[:, None] + SC; nb = M.max(0); ap = M.argmax(0)
        g = best + (GARB if garb is None else garb) * F
        newb = np.full(n + 1, NEG); bk = [None] * (n + 1)
        newb[0] = g[0]; bk[0] = (-1, None)
        for j in range(n):
            if g[j + 1] >= nb[j]: newb[j + 1] = g[j + 1]; bk[j + 1] = (j, None)
            else: newb[j + 1] = nb[j]; bk[j + 1] = (int(predjp[ap[j]]), int(starts[ap[j]]), float(SC[ap[j], j]) / F)
        best = newb; backs.append(bk)
    if not np.isfinite(best[n]): return None
    spans = []; j = n - 1
    for k in range(len(ch) - 1, -1, -1):
        jp, i = backs[k][j + 1][:2]
        if i is None: REP_STATS["garbage"] += 1
        else: spans.append((ch[k][0], ch[k][1], i, j)); REP_STATS["frame_scores"].append(backs[k][j + 1][2])
        j = jp
    spans.reverse(); REP_STATS["chunks"] += len(ch)
    if not spans or spans[0][2] != 0: return None
    if not always and not any(sp[2] <= spans[k - 1][3] for k, sp in enumerate(spans) if k): return None
    REP_STATS["repeats"] += sum(1 for k, sp in enumerate(spans) if k and sp[2] <= spans[k - 1][3])
    ev = []; ends = []; last = []
    for c0, c1, i, j in spans:
        res = force(em, max(0, c0 - 4), min(Tn, c1 + 4), W[i:j + 1])
        if res is None: return None
        ev += [(f, i + k) for k, f in enumerate(res[0])]
        if always: ends += list(res[1]); last += [c1] * len(res[1])
    if always: return ev, ends, last
    ev.sort()
    return ev, spans[-1][1]

def mp3_index(data):
    """byte offset of every Layer III frame, and the sample rate (MPEG-2: doubled, so a frame always lasts 1152 / rate)"""
    pos = 0
    if data[:3] == b"ID3":
        pos = 10 + ((data[6] & 127) << 21 | (data[7] & 127) << 14 | (data[8] & 127) << 7 | (data[9] & 127)) + (10 if data[5] & 16 else 0)
    BR = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; SRS = [44100, 48000, 32000]
    BR2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]
    def hdr(p):
        if p + 4 > len(data): return None
        h = int.from_bytes(data[p:p + 4], "big")
        if (h >> 21) & 0x7FF != 0x7FF or (h >> 19) & 3 not in (3, 2) or (h >> 17) & 3 != 1: return None
        bi, si = (h >> 12) & 15, (h >> 10) & 3
        if bi in (0, 15) or si == 3: return None
        if (h >> 19) & 3 == 2: return 144 * BR2[bi] * 1000 // SRS[si] + ((h >> 9) & 1), SRS[si]   # 72 * rate / (SRS / 2)
        return 144 * BR[bi] * 1000 // SRS[si] + ((h >> 9) & 1), SRS[si]
    offs, sr = [], 44100
    while pos < len(data):
        r = hdr(pos)
        if r and (pos + r[0] >= len(data) or hdr(pos + r[0])): offs.append(pos); sr = r[1]; pos += r[0]
        else: pos += 1
    # a Xing/Info first frame carries no audio for ffmpeg/Chrome: drop it
    if offs and any(t in data[offs[0]:offs[0] + 200] for t in (b"Xing", b"Info")): offs = offs[1:]
    return offs, sr

ALG = os.environ.get("ALG", "v4")
MAXCELLS = float(os.environ.get("MAXCELLS", "1.6e9"))  # frames x CTC states that one forced alignment may use (1 byte each)

def force2(em, f0, f1, wl):
    """like force, but -> starts, ends, total log-likelihood of the path (comparable between texts on the same frames)"""
    idx = [i for i, w in enumerate(wl) if w]; toks = [vocab[c] for i in idx for c in wl[i]]; own = [i for i in idx for _ in wl[i]]
    if not toks: return None
    rep = sum(1 for i in range(1, len(toks)) if toks[i] == toks[i - 1])
    if f1 - f0 < len(toks) + rep + 1: return None
    ali, sc = torchaudio.functional.forced_align(em[f0:f1].unsqueeze(0), torch.tensor([toks], dtype=torch.int32), blank=BLANK)
    spans = torchaudio.functional.merge_tokens(ali[0], sc[0].exp(), blank=BLANK)
    if len(spans) != len(toks): return None
    st, en = [None] * len(wl), [None] * len(wl)
    for sp, wi in zip(spans, own):
        if st[wi] is None: st[wi] = f0 + sp.start
        en[wi] = f0 + sp.end
    for i in range(len(wl)):
        if st[i] is None:
            p = next((j for j in range(i - 1, -1, -1) if en[j] is not None), None)
            st[i] = en[p] if p is not None else f0; en[i] = st[i]
    return st, en, float(sc[0].sum())

ISTIADHA = [norm(w) for w in "أعوذ بالله من الشيطان الرجيم".split()]

def preamble_fix(em, s, first, W, f_next, K):
    """A surah's file often opens with the isti'adha and the basmala, which are not in the ayah text: aligned without
    them, the first ayah takes their sound (and its own reading can be left out). The first K ayahs are aligned again
    in frames [0, f_next) - f_next is where ayah K+1 starts - with each possible opening (none, basmala, isti'adha,
    both), and the opening that explains the sound best is kept. -> starts, ends of the K ayahs, opening used"""
    body = [w for a in range(K) for w in W[a]]
    if s == 1: opts = [("none", []), ("isti'adha", ISTIADHA)]           # its basmala is ayah 1 (or, in prayer, silent)
    elif s == 9: opts = [("none", []), ("isti'adha", ISTIADHA)]
    else: opts = [("none", []), ("basmala", BASMALA), ("isti'adha + basmala", ISTIADHA + BASMALA), ("isti'adha", ISTIADHA)]
    best = None
    for name, pre in opts:
        r = force2(em, 0, f_next, pre + body)
        if r and (best is None or r[2] > best[3]): best = (name, len(pre), r, r[2])
    if not best: return None
    name, k, (st, en, ll), _ = best
    starts, ends = [], []; i = k
    for a in range(K):
        starts.append(st[i:i + len(W[a])]); ends.append(en[i:i + len(W[a])]); i += len(W[a])
    return starts, ends, name

def opening_anchor(em, W, kmin=1, maxa=15):
    """The first ayah (index >= kmin) whose start the model heard plainly - its first letter, and 10 of the 12 letters
    around it, match the text exactly - and the frame where it was heard: a sure end for the opening. -> (ayah, frame) or None"""
    hyp, hf = greedy(em)
    Wm = W[:min(len(W), kmin + maxa)]; ref, ast = [], []
    for wl in Wm:
        ast.append(len(ref))
        for w in wl: ref.extend(w)
    if len(ref) < 12 or not hyp: return None
    r = edlib.align("".join(ref), hyp, mode="HW", task="path")
    exact = np.zeros(len(ref), bool); hframe = [None] * len(ref); qi = 0; ti = r["locations"][0][0]
    for num, op in re.findall(r"(\d+)([=XIDM])", r["cigar"]):
        for _ in range(int(num)):
            if op == "=": exact[qi] = True; hframe[qi] = hf[ti]; qi += 1; ti += 1
            elif op in "XM": qi += 1; ti += 1
            elif op == "I": qi += 1
            elif op == "D": ti += 1
    for a in range(kmin, len(Wm)):
        c0 = ast[a]
        if c0 >= 6 and c0 + 6 <= len(ref) and exact[c0] and exact[c0 - 6:c0 + 6].sum() >= 10 and hframe[c0] is not None: return a, int(hframe[c0])
    return None

def opening_options(s):
    if s in (1, 9): return [("none", []), ("isti'adha", ISTIADHA)]   # al-Fatihah: its basmala is ayah 1; at-Tawbah: none
    return [("none", []), ("basmala", BASMALA), ("isti'adha + basmala", ISTIADHA + BASMALA), ("isti'adha", ISTIADHA)]

def choose_opening(em, s, W, whole=True):
    """Which opening (isti'adha, basmala, both, none) is heard before ayah 1: each is aligned, with the ayahs up to the
    first plainly heard ayah start (opening_anchor), in the frames before that start; the best explanation wins.
    -> (name, words, (ayah A, frame of its start), alignment of the opening + ayahs before A) or None"""
    anc = opening_anchor(em, W, 1)
    if not anc:
        if whole and em.shape[0] <= 240 * FPS: anc = (len(W), em.shape[0])   # a short surah: test against all of it
        else: return None
    A, fa = anc; body = [w for a in range(A) for w in W[a]]; best = None
    for name, pre in opening_options(s):
        r = force2(em, 0, max(1, fa - 2) if A < len(W) else fa, pre + body)
        if r and (best is None or r[2] > best[3][2]): best = (name, pre, anc, r)
    return best

def place_v4(em, W, anchors):
    """Every word of the surah is force-aligned in one pass, so all letters must appear in order: a refrain
    (Ar-Rahman, Al-Mursalat) or a phrase that repeats (Al-Fatihah) cannot be put in the wrong place.
    Long surahs are first cut at confident anchors (long runs of letters the model heard exactly)."""
    T = em.shape[0]; n = len(W)
    flat = [(a, i) for a in range(n) for i in range(len(W[a]))]; words_flat = [W[a][i] for a, i in flat]
    lens = [len(w) for w in words_flat]; cum = np.cumsum([0] + lens)
    # chunk boundaries: word index -> frame, from anchors (sorted), keeping each chunk small enough
    cuts = [(0, 0)]
    def cells(w0, w1, f0, f1): return (f1 - f0) * (2 * (cum[w1] - cum[w0]) + 1)
    if T * (2 * cum[-1] + 1) > MAXCELLS and anchors:
        last = (0, 0)
        cand = [(wi, f) for wi, f in anchors if wi > 0]
        for k, (wi, f) in enumerate(cand):
            nxt = cand[k + 1] if k + 1 < len(cand) else (len(words_flat), T)
            if cells(last[0], nxt[0], last[1], nxt[1]) > MAXCELLS and wi > last[0] and f > last[1]:
                cuts.append((wi, f)); last = (wi, f)
    cuts.append((len(words_flat), T))
    st = [None] * len(words_flat); en = [None] * len(words_flat); sc_all = []
    for (w0, f0), (w1, f1) in zip(cuts, cuts[1:]):
        if w1 <= w0: continue
        g0 = max(0, f0 - 15) if w0 else 0; g1 = min(T, f1 + 15) if w1 < len(words_flat) else T
        res = force(em, g0, g1, words_flat[w0:w1]) if cells(w0, w1, g0, g1) <= MAXCELLS * 1.3 else None
        if res is None:  # too big or too short: ayah by ayah inside this chunk (v3 style, bounded by the chunk)
            sub = []; a0 = flat[w0][0]; a1 = flat[w1 - 1][0]
            Wsub = [[words_flat[j] for j in range(w0, w1) if flat[j][0] == a] for a in range(a0, a1 + 1)]
            ss, ee, scs = place_v3(em[g0:g1], Wsub)
            k = w0
            for a in range(len(Wsub)):
                for i in range(len(Wsub[a])): st[k] = g0 + ss[a][i]; en[k] = g0 + ee[a][i]; k += 1
            sc_all += scs; continue
        s_, e_, sc = res; sc_all.append(sc)
        for j in range(w1 - w0): st[w0 + j] = s_[j]; en[w0 + j] = e_[j]
    starts = [[] for _ in range(n)]; ends = [[] for _ in range(n)]
    for k, (a, i) in enumerate(flat): starts[a].append(st[k]); ends[a].append(en[k])
    q = float(np.mean(sc_all)) if sc_all else 0.0
    return starts, ends, [q] * n, len(cuts) - 1

def place_v3(em, W):
    """Ayahs in order; each ayah is force-aligned together with the next ayah inside a window that grows with
    the reciter's own pace. The next ayah's words take the audio after this ayah, so the end of every ayah is
    decided by real speech, and a phrase that repeats (Al-Fatihah 1 & 3, the refrain of Ar-Rahman) cannot
    be matched in the wrong place."""
    T = em.shape[0]; n = len(W); Ls = [max(1, sum(len(w) for w in wl)) for wl in W]
    r0 = min(30.0, max(3.0, .8 * T / sum(Ls))); rates = []; starts, ends, scores = [None] * n, [None] * n, [0.0] * n; f0 = 0
    for a in range(n):
        r = float(np.median(rates[-15:])) if len(rates) >= 3 else r0
        B = W[a + 1] if a + 1 < n else []; LB = Ls[a + 1] if a + 1 < n else 0
        pad = (25 if a == 0 else 5) * FPS; res = None; grow = 1.0
        for _ in range(4):
            f1 = int(min(T, f0 + grow * 2.6 * (Ls[a] + LB) * r + pad))
            res = force(em, f0, f1, W[a] + B)
            if res is not None or f1 >= T: break
            grow *= 1.6
        if res is None:
            f1 = T; res = force(em, f0, T, W[a]) or ([f0] * len(W[a]), [f0] * len(W[a]), 0.0); B = []
        st, en, sc = res; k = len(W[a])
        starts[a], ends[a], scores[a] = st[:k], en[:k], sc
        span = en[k - 1] - st[0]
        if span > 0: rates.append(span / Ls[a])
        f0 = int(en[k - 1]) if B else f0
    return starts, ends, scores

PRAYER_FILES = {"talib"}   # collections whose surah files may hold only parts of the surah

def recited_pieces(em, s):
    """Which ayahs does the file hold, and where? Some 'complete' collections are put together from prayers: a surah's
    file can start or stop in the middle of the surah, skip a stretch (two prayers joined), or run on into the next
    surah. What the model heard is cut into pieces of 120 letters and each is looked up in the surah's text (a piece of
    another surah, even a similar story, differs in >= 47% of its letters; a piece of this one in <= 40%).
    -> [(first ayah, last ayah, first frame, end frame), ...] in order"""
    N = len(QPC[s - 1]); T = em.shape[0]; hyp, hf = greedy(em)
    R, own, ast, aen = [], [], {}, {}
    for a in range(1, N + 1):
        ast[a] = len(R)
        for w in words(s, a):
            for ch in w: R.append(ch); own.append(a)
        aen[a] = len(R) - 1
    R = "".join(R); C = 120
    if len(hyp) < 2 * C: return [(1, N, 0, T)]
    ch = []; cuts = list(range(0, len(hyp), C))
    if len(hyp) - cuts[-1] < C // 2: cuts.pop()          # a short remainder goes with the last piece
    for n_, i in enumerate(cuts):
        j = cuts[n_ + 1] if n_ + 1 < len(cuts) else len(hyp); r = edlib.align(hyp[i:j], R, mode="HW", task="locations")
        ch.append((i, j - 1, r["editDistance"] / (j - i), r["locations"][0][0], r["locations"][0][1]))
    pieces, cur = [], []
    for k, c in enumerate(ch):
        if cur:
            p = ch[cur[-1]]; gap = k - cur[-1]
            follows = p[4] - 300 <= c[3] <= p[4] + 250 + 150 * (gap - 1)
            if follows and (c[2] <= .40 or (gap == 1 and c[2] <= .45)): cur.append(k); continue   # it carries on
        if c[2] <= .40:
            if cur: pieces.append(cur)
            cur = [k]
    if cur: pieces.append(cur)
    if not pieces: return [(1, N, 0, T)]   # nothing heard clearly enough to tell: align the whole file as before
    pieces = [p for p in pieces if len(p) > 1 or ch[p[0]][2] <= .30]
    if not pieces: return [(1, N, 0, T)]
    out = []
    for n_, p in enumerate(pieces):
        c0, c1 = ch[p[0]], ch[p[-1]]; s0, e0 = c0[3], c1[4]
        a1 = own[min(len(own) - 1, s0 + 6)]; a2 = own[max(0, e0 - 6)]
        i0 = max(0, c0[0] - max(0, s0 - ast[a1]) - 10); i1 = min(len(hyp) - 1, c1[1] + max(0, aen[a2] - e0) + 10)
        f0 = max(0, hf[i0] - 50); f1 = min(T, hf[i1] + 100)
        before = ch[:p[0]]; after = ch[p[-1] + 1:]
        # pieces heard badly before the first part (or after the last) that still look like the surah's earlier (later) text
        likely_b = before and sum(1 for c in before if c[2] <= .52 and c[3] < s0) >= .6 * len(before)
        likely_a = after and sum(1 for c in after if c[2] <= .52 and c[3] > e0 - 100) >= .6 * len(after)
        if n_ == 0 and ((p[0] <= 2 and s0 < 200) or likely_b): a1, f0 = 1, 0      # the file starts with the surah
        if n_ == len(pieces) - 1 and ((p[-1] >= len(ch) - 3 and len(R) - e0 < 200) or likely_a): a2, f1 = N, T   # ... and ends with it
        if out:
            a1 = max(a1, out[-1][1] + 1); f0 = max(f0, out[-1][3])
        if a1 <= a2 and f1 - f0 > 50: out.append((a1, a2, f0, f1))
    if not out: return [(1, N, 0, T)]
    if len(out) == 1 and out[0][:2] == (1, N): return [(1, N, 0, T)] if out[0][2] < 1500 and out[0][3] > T - 1500 else out
    return out

def shift_times(segs, wt, rp, o):
    segs = [None if g is None else [round(g[0] + o, 2), round(g[1] + o, 2)] for g in segs]
    wt = [None if w is None else [round(t + o, 2) for t in w] for w in wt]
    if rp: rp = [r if not r else [[round(t + o, 2), k] for t, k in r] for r in rp]
    return segs, wt, rp

def align_surah(x, s, first=1, last=None, em=None):
    """first > 1: the recording leaves out the first ayahs (in the Haramain prayers the basmala, ayah 1 of al-Fatihah,
    is said silently); last < number of ayahs: it stops before the end. Ayahs outside get no timing."""
    last = last or len(QPC[s - 1])
    n = last - first + 1; W = [words(s, a) for a in range(first, last + 1)]
    em = emissions(x) if em is None else em; T = em.shape[0]; dur = len(x) / SR
    hyp, hf = greedy(em)
    ref, own = [], []
    for a, wl in enumerate(W):
        for wi, w in enumerate(wl):
            for ch in w: ref.append(ch); own.append(a)
    r = edlib.align("".join(ref), hyp, mode="HW", task="path")
    qi, ti = 0, r["locations"][0][0]; rf = [None] * len(ref)
    for num, op in re.findall(r"(\d+)([=XIDM])", r["cigar"]):
        for _ in range(int(num)):
            if op in "=XM": rf[qi] = hf[ti]; qi += 1; ti += 1
            elif op == "I": qi += 1
            elif op == "D": ti += 1
    known = [i for i, f in enumerate(rf) if f is not None]
    rf = np.interp(np.arange(len(ref)), known, [rf[i] for i in known])
    rs = [T] * n; re_ = [0] * n
    for i, a in enumerate(own): rs[a] = min(rs[a], rf[i]); re_[a] = max(re_[a], rf[i])
    starts, ends, scores = [], [], []; prev = 0; nchunks = 1; op = None
    if ALG == "v4":
        # anchors: first letter of a word inside a run of >= 12 letters matched exactly, at the frame where it was heard
        exact = np.zeros(len(ref), bool); qi = 0; ti = r["locations"][0][0]; hframe = [None] * len(ref)
        for num, op in re.findall(r"(\d+)([=XIDM])", r["cigar"]):
            for _ in range(int(num)):
                if op == "=": exact[qi] = True; hframe[qi] = hf[ti]; qi += 1; ti += 1
                elif op in "XM": qi += 1; ti += 1
                elif op == "I": qi += 1
                elif op == "D": ti += 1
        wstart = []; c = 0
        for a, wl in enumerate(W):
            for w in wl: wstart.append(c); c += len(w)
        anchors = []
        for wi, c0 in enumerate(wstart):
            if c0 >= 6 and c0 + 6 <= len(ref) and exact[c0 - 6:c0 + 6].all() and hframe[c0] is not None:
                if not anchors or hframe[c0] > anchors[-1][1] + 50: anchors.append((wi, int(hframe[c0])))
        op = choose_opening(em, s, W)
        pre = op[1] if op else []
        if pre:   # the opening is aligned with the surah, as an ayah of its own in front, then dropped
            starts, ends, scores, nchunks = place_v4(em, [pre] + W, [(wi + len(pre), f) for wi, f in anchors])
            starts, ends, scores = starts[1:], ends[1:], scores[1:]
        else: starts, ends, scores, nchunks = place_v4(em, W, anchors)
        if op: print(f"   opening of the file: {op[0]} (sure start: ayah {op[2][0] + first})", flush=True)
    elif ALG == "v3": starts, ends, scores = place_v3(em, W)
    for a in (range(n) if ALG == "v2" else []):
        lim = int(rs[a + 1]) + 30 if a + 1 < n else T
        f0 = int(max(prev, rs[a] - 60)); f1 = int(min(T, max(re_[a] + 110, f0 + 20), max(lim, f0 + 20)))
        need = 2 * sum(len(w) for w in W[a]) + 10
        if f1 - f0 < need: f1 = min(T, f0 + need)
        res = force(em, f0, f1, W[a])
        if res is None:  # rough positions only
            ln = [len(w) + 1 for w in W[a]]; c = np.cumsum([0] + ln)
            st = [rs[a] + (re_[a] - rs[a]) * c[i] / c[-1] for i in range(len(ln))]; en = st[1:] + [re_[a]]; sc = 0.0
        else: st, en, sc = res
        starts.append(st); ends.append(en); scores.append(sc); prev = max(prev, st[-1] + 1)
    if ALG != "v4" or not op:   # no ayah start heard plainly near the beginning: the older check after placing
        K = min(2, n - 1) if n > 1 else 1
        pf = preamble_fix(em, s, first, W, int(starts[K][0]) - 3 if K < n else T, K)
        if pf:
            for a in range(K): starts[a], ends[a] = pf[0][a], pf[1][a]
            print(f"   opening of the file: {pf[2]} (checked after placing)", flush=True)
    rms = rms_frames(x); nfr = len(rms); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    reps, rep_end = [None] * n, [None] * n
    for a in range(n):
        f1 = int(starts[a + 1][0]) - 8 if a + 1 < n else min(nfr, int(ends[a][-1]) + 600)
        out = refine_repeats(em, rms, thr, W[a], int(starts[a][0]) - 5, f1)
        if out:
            ev, rep_end[a] = out; reps[a] = ev; first = {}
            for f, k in ev: first.setdefault(k, f)
            starts[a] = [first.get(k, starts[a][k]) for k in range(len(W[a]))]
    def voice_end(f, limit):
        f, limit, q = int(f), int(min(limit, nfr)), 0
        while f < limit:
            q = q + 1 if rms[f] < thr else 0
            if q >= 8: return (f - q + 1) / FPS
            f += 1
        return limit / FPS
    segs, wt = [], []
    for a in range(n):
        nxt = starts[a + 1][0] if a + 1 < n else nfr
        st = max(0.0, starts[a][0] / FPS - .22); en = voice_end(ends[a][-1], nxt - 8) + .12
        if rep_end[a]: en = max(en, rep_end[a] / FPS + .12)
        if segs: st = max(st, segs[-1][1])
        en = min(dur, max(en, st + .3))
        if a + 1 < n: en = min(en, max(st + .3, nxt / FPS - .15))
        segs.append([round(st, 3), round(en, 3)]); wt.append([round(max(st, f / FPS + LEAD), 3) for f in starts[a]])
    nrep = sum(1 for e in reps if e)
    print(f"   aligned in {nchunks} piece(s); ayahs with a repeat after a waqf: {nrep}", flush=True)
    rp = [[[round(max(segs[a][0], f / FPS + LEAD), 3), k] for f, k in reps[a]] if reps[a] else None for a in range(n)]
    return segs, wt, scores, 1 - r["editDistance"] / max(1, len(ref)), (rp if nrep else None)

SILENT_BASMALA = {"qarafi"}   # recorded in the prayer at the Prophet's Mosque: the basmala of al-Fatihah is not heard

def src_surah(rec, s):
    if rec == "talib": return f"https://media.way2quran.com/ahmed-bin-talib-hamid/hafs-an-asim/{s:03d}.mp3", True   # way2quran, 320 kbps
    if rec == "usama": return f"https://media.way2quran.com/osama-muhammad-abu-zaid/hafs-an-asim/{s:03d}.mp3", True
    if rec == "yasser_saudi": return json.load(open("data/yasser_saudi.json"))[str(s)]["u"], False
    if rec == "bandar": return f"https://cdn.mp3quran.net/audio/bandar-baleela/r1/{s:03d}.mp3", True
    if rec == "husary_iza3a": return f"https://download.quranicaudio.com/quran/mahmood_khaleel_al-husaree_iza3a/{s:03d}.mp3", True
    if rec == "burhaji": return f"https://archive.org/download/HaramainBurhaji/{s:03d}.mp3", True   # Haramain Recordings, Prophet's Mosque
    if rec == "rajih_khallad": return f"https://media.way2quran.com/muhammad-karim-saeed-rajeh/khalaad-an-hamzah/{s:03d}.mp3", True   # Karim Rajih, riwayah of Khallad 'an Hamzah (Kufi ayah count, like Hafs), 56 kbps
    if rec == "rajih": return f"https://archive.org/download/muhammad-karim-rajeh_hefs/{s:03d}.mp3", True   # Karim Rajih, Hafs: the recording at midad.com/collection/35271 (its links end after 7 days)
    if rec == "kurdi": return f"https://archive.org/download/abo-alhasan-mohyy-aldeen-alkordy-128kb-114sora-islamway.com/{s:03d}.mp3", True   # Muhyi ad-Din Al-Kurdi, 128 kbps: the recording at midad.com/collection/35068
    if rec == "khalid_ghamdi": return f"https://cdn.mp3quran.net/audio/khalid-ghamdi/r1/{s:03d}.mp3", True   # Khalid bin Ali Al-Ghamdi, 128 kbps
    if rec == "masarawi": return f"https://cdn.mp3quran.net/audio/ahmad-masarawi/r1/{s:03d}.mp3", True      # Ahmad Isa Al-Ma'sarawi, Hafs, murattal: mp3quran moshaf 289, the recording at surahquran.com/sheikh-qari-5.html
    if rec == "sufi": return f"https://cdn.mp3quran.net/audio/abdulrasheed-sufi/r3/{s:03d}.mp3", True      # Abdul Rashid Sufi, Hafs, murattal: mp3quran moshaf 258
    if rec == "sufi_khalaf": return f"https://cdn.mp3quran.net/audio/abdulrasheed-sufi/r1/{s:03d}.mp3", True   # ... Khalaf 'an Hamzah (Kufi ayah count, like Hafs): moshaf 64, the recording at surahquran.com/sheikh-qari-65.html
    if rec == "akhdar": return f"https://cdn.mp3quran.net/audio/ibrahim-akhdar/r1/{s:03d}.mp3", True      # Ibrahim Al-Akhdar, Hafs, murattal: mp3quran moshaf 1 (way2quran.com has the same files)
    if rec == "ranjdar":   # Ranjdar Azad Majid, Hafs, a quick khatmah (hadr): the recording at midad.com/collection/464648; surahs 87-114 are one file (copies that split it cut Al-Fajr too early)
        return "https://archive.org/download/quran-karim-souar--Ranjdar-azad/" + (f"Quran_S{s:03d}.mp3" if s < 87 else "Quran_S087-S114.mp3"), True
    if rec == "shaheen": return f"https://cdn.mp3quran.net/audio/ahmad-shaheen/r1/{s:03d}.mp3", True      # Ahmad Khalil Shaheen, murattal, 128 kbps
    if rec == "tablawi": return f"https://cdn.mp3quran.net/audio/muhammad-tablawi/r1/{s:03d}.mp3", True   # Muhammad At-Tablawi, murattal, 128 kbps
    if rec == "tablawi_mjw": return f"https://cdn.mp3quran.net/audio/muhammad-tablawi/r2/{s:03d}.mp3", True   # ... mujawwad (way2quran has the same at 16 kbps)
    if rec == "mustafa": return f"https://cdn.mp3quran.net/audio/mustafa-ismail/r1/{s:03d}.mp3", True   # mp3quran moshaf 125, murattal, all 114
    if os.path.exists(f"data/{rec}_src.json"):   # tilawatalharamain.com mushafs (scripts/haramain_src.py)
        u = json.load(open(f"data/{rec}_src.json"))[str(s)]["u"]; return u, "archive.org" in u   # archive.org lets browsers read byte ranges; the other hosts do not (no CORS)
    raise SystemExit("unknown reciter " + rec)

SHARED = {"ranjdar": (87, 114)}   # surahs that are together in one file

def shared_piece(em, s, s0, s1, rms):
    """where surah s is in a file that holds surahs s0..s1: from the pause after the surah before it till the pause after its own last letter -> frames"""
    hyp, hf = greedy(em); R = []; at = {}
    for q in range(s0, s1 + 1):
        i = len(R)
        for a in range(1, len(QPC[q - 1]) + 1): R += list("".join(words(q, a)))
        at[q] = (i, len(R) - 1)
    r = edlib.align(hyp, "".join(R), mode="NW", task="path"); hi = ri = 0; fr = [None] * len(R)
    for num, op in re.findall(r"(\d+)([=XIDM])", r["cigar"]):
        n = int(num)
        if op == "=":
            if n >= 3:
                for k in range(n): fr[ri + k] = hf[hi + k]
            hi += n; ri += n
        elif op in "XM": hi += n; ri += n
        elif op == "I": hi += n
        else: ri += n
    def first(q): return next(f for f in fr[at[q][0]:at[q][1] + 1] if f is not None)
    def last(q): return next(f for f in reversed(fr[at[q][0]:at[q][1] + 1]) if f is not None)
    thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    def border(q):   # between surah q and the next one: the middle of the first pause of 0.12 s or more
        f0, f1 = last(q) + 2, first(q + 1) - 2; run = 0
        for f in range(f0, f1 + 1):
            if f < f1 and rms[min(f, len(rms) - 1)] < thr: run += 1
            else:
                if run >= 6: return f - run // 2 - 1
                run = 0
        return min(f1, f0 + 10)
    return (0 if s == s0 else border(s - 1)), (em.shape[0] if s == s1 else border(s)), r["editDistance"] / max(1, len(hyp))

def describe(url, data):
    """how the file is encoded and whether a browser may read it (CORS, byte ranges), printed once per job"""
    if url.lower().endswith(".mp3"):
        offs, sr = mp3_index(data[:3_000_000]); sizes = {offs[i + 1] - offs[i] for i in range(min(len(offs) - 1, 3000))}
        tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI") if t in data[:20000]]
        fmt = f"mp3 {'VBR' if len(sizes) > 3 else 'CBR'} ({len(sizes)} frame sizes), header {tag or 'none'}, sample rate {sr}"
    else: fmt = url.rsplit(".", 1)[-1]
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"Origin": "https://mirdat.github.io", "User-Agent": "Mozilla/5.0", "Range": "bytes=0-1"}), timeout=30)
        acao = f"{r.headers.get('Access-Control-Allow-Origin')}, range request -> HTTP {r.status} {r.headers.get('Content-Range')}, expose {r.headers.get('Access-Control-Expose-Headers')}"
    except Exception as e: acao = f"? {e}"
    print(f"format: {fmt}; CORS {acao}", flush=True)

def byte_range(offs, sr, size, g):
    """the bytes of the mp3 frames that hold a cut (a few frames early: the bit reservoir), and the time of the first one"""
    fd = 1152 / sr; k0 = max(0, min(int(g[0] / fd), len(offs) - 1) - 6); k1 = min(len(offs), int(np.ceil(g[1] / fd)) + 2)
    return [int(offs[k0]), int(offs[k1]) if k1 < len(offs) else int(size), round(k0 * fd, 4)]

def run_surah(rec, tag, surahs):
    out = {}; os.makedirs("data/parts", exist_ok=True); described = False
    done = json.load(open(f"data/{rec}.json")) if os.environ.get("SKIP_DONE") == "1" and os.path.exists(f"data/{rec}.json") else {}
    only = {int(v) for v in os.environ.get("ONLY", "").split(",") if v.strip()}   # align these again, even if done
    for s in surahs:
        t0 = time.time()
        if only and s not in only: continue
        if str(s) in done and s not in only: continue
        try:
            url, ranges = src_surah(rec, s); data = get(url); x = decode(data)
            if not described: describe(url, data); described = True
            em = emissions(x); N = len(QPC[s - 1]); T = em.shape[0]
            shared = SHARED.get(rec) if rec in SHARED and SHARED[rec][0] <= s <= SHARED[rec][1] else None
            if os.environ.get("SAVE_EM") == "1" and (not shared or s == shared[0]):   # for the check that follows (run_check)
                os.makedirs("em", exist_ok=True); io_ = mp3_index(data) if ranges else ([], 0)
                np.savez_compressed(f"em/{rec}_{s - 1:03d}.npz", em=np.maximum(em.numpy(), -30).round(2).astype(np.float16), rms=rms_frames(x), dur=len(x) / SR, offs=np.array(io_[0], np.int64), sr=io_[1], size=len(data))
            pieces = recited_pieces(em, s) if os.environ.get("PIECES", "1" if rec in PRAYER_FILES else "0") == "1" else [(1, N, 0, T)]
            if shared:
                f0, f1, off_ = shared_piece(em, s, *shared, rms_frames(x)); pieces = [(1, N, f0, f1)]; print(f"   {s} in the shared file at {f0 / FPS:.1f}-{f1 / FPS:.1f}s (letters of the whole file misheard {off_:.2f})", flush=True)
            whole = pieces == [(1, N, 0, T)]
            if not whole: print(f"   the file holds: " + ", ".join(f"ayahs {a1}-{a2} at {f0 / FPS:.0f}-{f1 / FPS:.0f}s" for a1, a2, f0, f1 in pieces)
                                + f" (of {N} ayahs, {T / FPS:.0f}s)", flush=True)
            segs, wt, rp, sc, sims = [None] * N, [None] * N, [None] * N, [], []; anyrp = False
            for a1, a2, f0, f1 in pieces:
                xp, ep = (x, em) if whole else (x[f0 * 320:f1 * 320], em[f0:f1])
                first = max(a1, 2 if s == 1 and a1 == 1 and rec in SILENT_BASMALA else 1)
                g, w, q, sim, r = align_surah(xp, s, first, a2, ep)
                if s == 1 and first == 1 and rec not in SILENT_BASMALA:
                    # recorded in prayer? then the basmala (ayah 1) is said silently: try without it, keep it only if it fits better
                    alt = align_surah(xp, s, 2, a2, ep)
                    q1, q2 = float(np.mean(q)), float(np.mean(alt[2]))
                    print(f"   al-Fatihah with the basmala heard: q {q1:.3f}; said silently: q {q2:.3f}", flush=True)
                    if q2 > q1 + .03: first = 2; g, w, q, sim, r = alt
                if f0: g, w, r = shift_times(g, w, r, f0 / FPS)
                segs[first - 1:a2], wt[first - 1:a2] = g, w
                if r: rp[first - 1:a2] = r; anyrp = True
                sc += list(q); sims.append((sim, len(g)))
            sim = sum(a * b for a, b in sims) / max(1, sum(b for _, b in sims))
            e = {"u": url, "segs": segs, "w": wt, "q": round(float(np.mean(sc)), 3), "sim": round(sim, 3), "dur": round(len(x) / SR, 2)}
            if not whole: e["pc"] = [[round(f0 / FPS, 2), round(f1 / FPS, 2)] for _, _, f0, f1 in pieces]
            if anyrp: e["r"] = [r or [] for r in rp]
            offs = mp3_index(data)[0] if ranges else []
            if ranges and len(offs) > 100:
                offs, sr = mp3_index(data); b = [None if g is None else byte_range(offs, sr, len(data), g) for g in segs]
                e["b"] = b; e["frames"] = len(offs); e["dur"] = round(len(x) / SR, 2)
            out[str(s)] = e
            fs = REP_STATS["frame_scores"]
            if fs: print(f"   repeats {REP_STATS['repeats']}, pieces {REP_STATS['chunks']}, not part of the ayah {REP_STATS['garbage']}; "
                         f"log-prob per frame of the pieces read: p5 {np.percentile(fs, 5):.2f} median {np.median(fs):.2f}", flush=True)
            for k in REP_STATS: REP_STATS[k] = [] if k == "frame_scores" else 0
            if rp:
                shown = 0
                for a, r in enumerate(rp):
                    if r and shown < 12:
                        seq = [k for _, k in r]; print(f"     {s}:{a + 1} ({len(wt[a])} words) read as", " ".join(str(k + 1) for k in seq), flush=True); shown += 1
            low = [i + 1 for i, q in enumerate(sc) if q < .35]
            print(s, "ok q", e["q"], "sim", e["sim"], "low ayahs", low[:20], f"{time.time() - t0:.0f}s for {len(x) / SR:.0f}s audio", flush=True)
        except Exception as ex:
            import traceback; traceback.print_exc(); print(s, "failed", ex, flush=True)
        json.dump(out, open(f"data/parts/{rec}__{tag}.json", "w"), separators=(",", ":"))

def run_juz(rec, tag, juzs):
    """A mushaf with one file per juz: find which ayahs a file holds and where each surah starts in it, then every surah is
    cut out (between pauses) and aligned like a surah file. -> data/parts/<rec>__<tag>.json, joined by merge_juz.py"""
    from mp3toc import toc_offsets
    J = json.load(open("quran.json"))["j"]; ay = [(s, a) for s in range(1, 115) for a in range(1, len(QPC[s - 1]) + 1)]
    src = json.load(open(f"data/{rec}_src.json")); os.makedirs("data/parts", exist_ok=True); out = {}
    for jz in juzs:
        t0 = time.time()
        try:
            u = src[str(jz)]["u"]; data = get(u); x = decode(data); describe(u, data) if jz == juzs[0] else None
            em = emissions(x); T = em.shape[0]; hyp, hf = greedy(em); rms = rms_frames(x); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
            inj = [i for i, (s, a) in enumerate(ay) if J[s - 1][a - 1] == jz]; ext = list(range(max(0, inj[0] - 12), min(len(ay), inj[-1] + 13)))   # juz limits differ a little between mushafs
            R, own = [], []
            for i in ext:
                for w in words(*ay[i]):
                    for ch in w: R.append(ch); own.append(i)
            r = edlib.align(hyp, "".join(R), mode="HW", task="path"); hi, ri = 0, r["locations"][0][0]; at = [None] * len(R)
            for num, op in re.findall(r"(\d+)([=XIDM])", r["cigar"]):
                n = int(num)
                if op == "=":
                    if n >= 3:
                        for k in range(n): at[ri + k] = hf[hi + k]
                    hi += n; ri += n
                elif op in "XM": hi += n; ri += n
                elif op == "I": hi += n
                else: ri += n
            fr = {i: [] for i in ext}; ln = {i: 0 for i in ext}
            for k, i in enumerate(own):
                ln[i] += 1
                if at[k] is not None: fr[i].append((k, at[k]))
            heard = [i for i in ext if len(fr[i]) >= .4 * ln[i]]
            if not heard: raise ValueError("nothing of this juz is heard")
            lo, hi_ = heard[0], heard[-1]; gaps = [ay[i] for i in range(lo, hi_ + 1) if len(fr[i]) < .2 * ln[i]]
            print(f"juz {jz}: {T / FPS:.0f}s, ayahs {ay[lo]} - {ay[hi_]} (mushaf: {ay[inj[0]]} - {ay[inj[-1]]}), letters misheard {r['editDistance'] / max(1, len(hyp)):.2f}, hardly heard: {gaps[:15]}", flush=True)
            groups = []
            for i in range(lo, hi_ + 1):
                s, a = ay[i]
                if groups and groups[-1][0] == s: groups[-1][2] = a; groups[-1][4] = i
                else: groups.append([s, a, a, i, i])
            first = lambda i: next((fr[k][0][1] for k in range(i, hi_ + 1) if fr[k]), T); last = lambda i: next((fr[k][-1][1] for k in range(i, lo - 1, -1) if fr[k]), 0)
            def pause(f0, f1, back=False):   # the first (last) quiet stretch of 0.2 s or more
                run = 0; rngs = []
                for f in range(max(0, f0), min(T, f1)):
                    if rms[min(f, len(rms) - 1)] < thr: run += 1
                    else:
                        if run >= 10: rngs.append((f - run, f))
                        run = 0
                if run >= 10: rngs.append((min(T, f1) - run, min(T, f1)))
                return (rngs[-1] if back else rngs[0]) if rngs else None
            st = []
            for g, (s, a1, a2, i1, i2) in enumerate(groups):
                f = first(i1)
                if g == 0:
                    if a1 == 1: st.append(0)
                    else: q = pause(f - 200, f - 2, True); st.append(max(0, q[1] - 8 if q else f - 15))
                else: l = last(groups[g - 1][4]); q = pause(l + 2, f - 2); st.append(min(q[0] + 12, q[1] - 2) if q else min(l + 12, max(l + 1, f - 5)))
            parts = {}
            for g, (s, a1, a2, i1, i2) in enumerate(groups):
                f0 = st[g]; f1 = st[g + 1] if g + 1 < len(groups) else min(T, last(i2) + 250); ep = em[f0:f1]; xp = x[f0 * 320:f1 * 320]
                sg, wt, sc, sim, rp = align_surah(xp, s, a1, a2, ep)
                if s == 1 and a1 == 1:
                    alt = align_surah(xp, s, 2, a2, ep)
                    if float(np.mean(alt[2])) > float(np.mean(sc)) + .03: a1 = 2; sg, wt, sc, sim, rp = alt; print("   al-Fatihah: the basmala is not heard", flush=True)
                sg, wt, rp = shift_times(sg, wt, rp, f0 / FPS)
                parts[str(s)] = {"a": [a1, a2], "segs": sg, "w": wt, "q": round(float(np.mean(sc)), 3), "sim": round(sim, 3)}
                if rp: parts[str(s)]["r"] = [k or [] for k in rp]
                print(f"   {s}:{a1}-{a2} at {f0 / FPS:.1f}-{f1 / FPS:.1f}s ok q {parts[str(s)]['q']} sim {parts[str(s)]['sim']}", flush=True)
            e = {"u": u, "dur": round(len(x) / SR, 2), "sz": len(data), "p": parts}
            if u.lower().endswith(".mp3") and data[4:8] != b"ftyp":
                tc, why = toc_offsets(data); print("   seek table:", why, flush=True)
                if tc: e["toc"], e["td"] = tc
            out[str(jz)] = e; print(f"juz {jz} done in {time.time() - t0:.0f}s", flush=True)
        except Exception as ex:
            import traceback; traceback.print_exc(); print("juz", jz, "failed", ex, flush=True)
        json.dump(out, open(f"data/parts/{rec}__{tag}.json", "w"), separators=(",", ":"))

def run_head(rec, tag, surahs):
    """Re-do only the opening of surahs already aligned (data/<rec>.json): the isti'adha / basmala is found and
    aligned with the ayahs up to the first ayah start heard plainly (choose_opening); those ayahs are cut again.
    Only the start of each file is decoded and listened to."""
    D = json.load(open(f"data/{rec}.json")); out = {}; os.makedirs("data/parts", exist_ok=True); flags = []
    for s in surahs:
        e = D.get(str(s))
        if not e: continue
        t0 = time.time()
        try:
            if any(g is None for g in e["segs"][1:]) or (e["segs"][0] is None and s != 1):
                print(s, "opening: the file holds only part of the surah - left as it is", flush=True); continue
            first = 2 if e["segs"][0] is None else 1; off = first - 1
            W = [words(s, a) for a in range(first, len(QPC[s - 1]) + 1)]; n = len(W)
            data = get(e["u"]); la = min(n - 1, 16)
            tl = e["w"][off + la][0] + 10 if la > 0 else 120
            lim = min(max(90.0, tl), 420.0); x = decode(data, lim); em = emissions(x); T = em.shape[0]
            op = choose_opening(em, s, W, whole=len(x) / SR < lim - 1)
            if not op: print(s, "opening: no ayah start heard plainly - left as it is", flush=True); continue
            name, pre, (A, fa), (st, en, ll) = op
            starts, ends = [], []; i = len(pre)
            for a in range(A): starts.append(st[i:i + len(W[a])]); ends.append(en[i:i + len(W[a])]); i += len(W[a])
            rms = rms_frames(x); nfr = len(rms); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
            def voice_end(f, limit):
                f, limit, q = int(f), int(min(limit, nfr)), 0
                while f < limit:
                    q = q + 1 if rms[f] < thr else 0
                    if q >= 8: return (f - q + 1) / FPS
                    f += 1
                return limit / FPS
            old = [e["segs"][off + a] for a in range(min(A + 1, n))]
            # ayah A starts where it was heard plainly; if the old timings put it elsewhere, move its start there
            sA = max(0.0, fa / FPS + LEAD - .1)
            if A < n and abs(e["segs"][off + A][0] - sA) > .6:
                flags.append((s, A + first)); e["segs"][off + A][0] = round(sA, 3)
                e["w"][off + A][0] = round(max(sA, fa / FPS + LEAD), 3)
            r_all = e.get("r") or [None] * len(e["segs"])
            for a in range(A):
                nxt = starts[a + 1][0] if a + 1 < A else (fa if A < n else nfr)
                rr = refine_repeats(em, rms, thr, W[a], int(starts[a][0]) - 5, int(nxt) - 8 if a + 1 < A or A < n else min(nfr, int(ends[a][-1]) + 600))
                rep_end = None
                if rr:
                    ev, rep_end = rr; fst = {}
                    for f, k in ev: fst.setdefault(k, f)
                    starts[a] = [fst.get(k, starts[a][k]) for k in range(len(W[a]))]
                st_ = max(0.0, starts[a][0] / FPS - .22); en_ = voice_end(ends[a][-1], nxt - 8) + .12
                if rep_end: en_ = max(en_, rep_end / FPS + .12)
                if a > 0: st_ = max(st_, e["segs"][off + a - 1][1])
                en_ = max(en_, st_ + .3)
                if a + 1 < A or A < n: en_ = min(en_, max(st_ + .3, nxt / FPS - .15))
                if a + 1 == A and A < n: en_ = min(en_, max(st_ + .3, e["segs"][off + A][0]))
                en_ = min(en_, len(x) / SR)
                e["segs"][off + a] = [round(st_, 3), round(en_, 3)]
                e["w"][off + a] = [round(max(st_, f / FPS + LEAD), 3) for f in starts[a]]
                r_all[off + a] = [[round(max(st_, f / FPS + LEAD), 3), k] for f, k in rr[0]] if rr else None
            if any(r_all): e["r"] = r_all
            else: e.pop("r", None)
            if e.get("b"):
                offs, sr = mp3_index(data); fd = 1152 / sr
                for a in range(min(A + 1, n)):
                    g0, g1 = e["segs"][off + a]; k0 = max(0, int(g0 / fd) - 3); k1 = min(len(offs), int(np.ceil(g1 / fd)) + 2)
                    e["b"][off + a] = [offs[k0], offs[k1] if k1 < len(offs) else len(data), round(k0 * fd, 4)]
            out[str(s)] = e
            new = [e["segs"][off + a] for a in range(min(A + 1, n))]
            ch = " CHANGED" if any(abs(o[0] - nw[0]) > .3 or abs(o[1] - nw[1]) > .3 for o, nw in zip(old, new)) else ""
            print(f"{s} opening: {name}; " + (f"ayah {A + first} heard plainly at {fa / FPS:.2f}s" if A < n else "whole surah tested") + f"; ayahs 1-{min(A + 1, n) + off}: {old} -> {new}{ch} ({time.time() - t0:.0f}s)", flush=True)
        except Exception as ex:
            print(s, "failed", repr(ex), flush=True)
    if flags: print("ayah starts moved to where they were heard plainly (the old timings after them may need a full re-run):", flags, flush=True)
    json.dump(out, open(f"data/parts/{rec}__{tag}.json", "w"), ensure_ascii=False, separators=(",", ":"))

ENH = {"none": "", "band": "highpass=f=120,lowpass=f=6000", "denoise": "highpass=f=100,afftdn=nr=20:nf=-30:tn=1", "loud": "highpass=f=100,dynaudnorm=f=250:g=11",
       "clear": "highpass=f=150,equalizer=f=300:t=q:w=1:g=-5,equalizer=f=2800:t=q:w=1:g=6", "gate": "highpass=f=120,compand=attacks=0.005:decays=0.12:points=-80/-120|-35/-60|-20/-26|0/0",
       "slow": "atempo=0.85", "fast": "atempo=1.15", "low": "asetrate=16000*0.94,aresample=16000", "high": "asetrate=16000*1.06,aresample=16000"}
def run_enh(rec, surahs):
    """does cleaning the sound first (old, echoing recordings) let the model hear more? share of letters misheard per filter"""
    for s in surahs:
        x = decode(get(src_surah(rec, s)[0])); R = "".join("".join(words(s, a)) for a in range(1, len(QPC[s - 1]) + 1))
        for name, af in ENH.items():
            y = x
            if af: y = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", af, "-ar", str(SR), "-f", "f32le", "-"], input=x.tobytes(), capture_output=True, check=True).stdout, np.float32).copy()
            h, _ = greedy(emissions(y)); print(f"{s} {name:8s} misheard {edlib.align(h, R, mode='NW')['editDistance'] / len(R):.3f} heard {len(h)} of {len(R)}", flush=True)

def run_hyp(rec, surahs):
    """print what the model hears in each file (letters, with the time every 2 s), to see what a recording holds"""
    D = json.load(open(f"data/{rec}.json")) if os.path.exists(f"data/{rec}.json") else {}
    for s in surahs:
        u = D[str(s)]["u"] if str(s) in D else src_surah(rec, s)[0]
        x = decode(get(u)); em = emissions(x); hyp, hf = greedy(em)
        print(f"== {s}: {len(x) / SR:.1f}s; text: {''.join(''.join(w) for w in QPC[s - 1][0])[:60]}", flush=True)
        line, t0 = "", 0.0
        for c, f in zip(hyp, hf):
            if f / FPS - t0 >= 2: print(f"  {t0:6.1f} {line}", flush=True); line, t0 = "", f / FPS
            line += c
        print(f"  {t0:6.1f} {line}", flush=True)

def align_file(x, s, a):
    """word starts (s) inside one ayah file; a basmala at the start of the file is recognised and skipped"""
    em = emissions(x); W = words(s, a); hyp, _ = greedy(em); pre = []
    if a == 1 and s not in (1, 9) and hyp.startswith("بسم"): pre = BASMALA
    res = force(em, 0, em.shape[0], pre + W)
    if res is None: return None
    rms = rms_frames(x); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    out = refine_repeats(em, rms, thr, W, 0, em.shape[0])
    if out: return [[round(max(0.0, f / FPS + LEAD), 2), k] for f, k in out[0]]   # (time, word) events: goes back on a repeat
    return [round(max(0.0, f / FPS + LEAD), 2) for f in res[0][len(pre):]]

def run_ayah(rec, tag, surahs):
    """one file per ayah (everyayah.com); word starts relative to each file"""
    folder = rec[3:] if rec.startswith("ea_") else rec
    jobs = [(s, a) for s in surahs for a in range(1, len(QPC[s - 1]) + 1)]
    def fetch(sa):
        s, a = sa
        try: return sa, decode(get(f"https://everyayah.com/data/{folder}/{s:03d}{a:03d}.mp3"))
        except Exception as ex: return sa, ex
    out = {}; os.makedirs("data/parts", exist_ok=True); t0 = time.time(); secs = 0; bad = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for (s, a), x in ex.map(fetch, jobs):
            row = out.setdefault(str(s), [None] * len(QPC[s - 1]))
            if isinstance(x, Exception) or len(x) < SR * .2: bad += 1; continue
            secs += len(x) / SR
            w = align_file(x, s, a)
            if w is None: bad += 1; continue
            row[a - 1] = w
            if a == len(QPC[s - 1]):
                print(s, "done", f"{secs / 60:.0f} min audio in {(time.time() - t0) / 60:.0f} min, failed {bad}", flush=True)
                json.dump(out, open(f"data/parts/{rec}__{tag}.json", "w"), separators=(",", ":"))
    json.dump(out, open(f"data/parts/{rec}__{tag}.json", "w"), separators=(",", ":"))

def run_calib(rid, surahs):
    errs, bnd, ayah_errs = [], [], []
    for s in surahs:
        d = json.loads(get(f"https://api.qurancdn.com/api/qdc/audio/reciters/{rid}/audio_files?chapter={s}&segments=true"))["audio_files"][0]
        t0 = time.time(); x = decode(get(d["audio_url"])); segs, wt, sc, sim, rp = align_surah(x, s)
        e1 = []
        for v in d["verse_timings"]:
            a = int(v["verse_key"].split(":")[1]); ours = wt[a - 1]
            for seg in v.get("segments") or []:
                if len(seg) >= 3 and 1 <= seg[0] <= len(ours): e1.append(ours[seg[0] - 1] - seg[1] / 1000)
            bnd.append(segs[a - 1][0] - v["timestamp_from"] / 1000)
        if len(e1) <= 40: print("  words ours-ref:", [round(v, 2) for v in e1])
        e2 = []
        for v in d["verse_timings"]:
            a = int(v["verse_key"].split(":")[1]); t0v, t1v = v["timestamp_from"] / 1000, v["timestamp_to"] / 1000
            w = align_file(x[int(t0v * SR):int(t1v * SR)], s, a)
            if not w: continue
            if isinstance(w[0], list):
                fst = {}
                for t, k in w: fst.setdefault(k, t)
                w = [fst.get(k, 0) for k in range(max(fst) + 1)]
            for seg in v.get("segments") or []:
                if len(seg) >= 3 and 1 <= seg[0] <= len(w): e2.append(w[seg[0] - 1] + t0v - seg[1] / 1000)
        e2 = np.array(e2) if e2 else np.zeros(1); ayah_errs.extend(e2.tolist())
        print(f"   per-ayah files: bias {np.median(e2):+.3f}s |err| median {np.median(abs(e2)):.3f}s p90 {np.percentile(abs(e2), 90):.3f}s", flush=True)
        ast = np.array([segs[int(v["verse_key"].split(":")[1]) - 1][0] - v["timestamp_from"] / 1000 for v in d["verse_timings"]])
        print(f"   ayah starts vs ref: median {np.median(ast):+.3f}s |err| p90 {np.percentile(abs(ast), 90):.3f}s worst {ast[np.argmax(abs(ast))]:+.2f}s", flush=True)
        e1 = np.array(e1); errs += e1.tolist()
        print(f"surah {s}: {len(x) / SR:.0f}s audio in {time.time() - t0:.0f}s; word start error median {np.median(e1):+.3f}s, "
              f"|err| median {np.median(abs(e1)):.3f}s p90 {np.percentile(abs(e1), 90):.3f}s, >0.3s {np.mean(abs(e1) > .3) * 100:.1f}%", flush=True)
    e = np.array(errs); b = np.array(bnd)
    print(f"ALL words {len(e)}: bias {np.median(e):+.3f}s, |err| median {np.median(abs(e)):.3f} p75 {np.percentile(abs(e), 75):.3f} "
          f"p90 {np.percentile(abs(e), 90):.3f} p98 {np.percentile(abs(e), 98):.3f}; ayah start vs ref median {np.median(b):+.3f}s |p90| {np.percentile(abs(b), 90):.3f}s", flush=True)
    a2 = np.array(ayah_errs); print(f"ALL per-ayah-file words {len(a2)}: bias {np.median(a2):+.3f}s |err| median {np.median(abs(a2)):.3f} p90 {np.percentile(abs(a2), 90):.3f}", flush=True)

def run_reptest(rid, surahs, per_surah=40):
    """Synthetic check of the repeat finder on quran.com recordings with known word timings: every ayah of >= 5
    words is cut and re-joined (with a pause) as: plain; a waqf without a repeat; an i'adah going back 1, 2 or 3
    words; the whole ayah read twice. The finder must report exactly the words in the order they are heard."""
    stats = collections.Counter(); terr = []
    for s in surahs:
        d = json.loads(get(f"https://api.qurancdn.com/api/qdc/audio/reciters/{rid}/audio_files?chapter={s}&segments=true"))["audio_files"][0]
        x = decode(get(d["audio_url"])); done = 0
        for v in d["verse_timings"]:
            a = int(v["verse_key"].split(":")[1]); W = words(s, a); n = len(W)
            seg = [g for g in (v.get("segments") or []) if len(g) >= 3]
            if n < 5 or len(seg) != n or done >= per_surah: continue
            done += 1; ws = [g[1] / 1000 for g in seg]; we = [g[2] / 1000 for g in seg]
            a0, a1 = max(0, v["timestamp_from"] / 1000 - .15), v["timestamp_to"] / 1000 + .1
            cut = lambda t0, t1: x[int(t0 * SR):int(t1 * SR)]
            gap = lambda sec: np.zeros(int(sec * SR), np.float32)
            k = n // 2; cases = [("plain", [cut(a0, a1)], list(range(n)), None),
                                 ("waqf", [cut(a0, we[k]), gap(.7), cut(ws[k + 1], a1)], list(range(n)), None)]
            for back in (1, 2, 3):
                m = k - back + 1
                if m < 0: continue
                cases.append((f"back{back}", [cut(a0, we[k]), gap(.7), cut(ws[m], a1)], list(range(k + 1)) + list(range(m, n)), (we[k] - a0 + .7, ws[m])))
            cases.append(("twice", [cut(a0, a1), gap(.8), cut(a0, a1)], list(range(n)) * 2, (a1 - a0 + .8, a0)))
            for name, parts, want, shift in cases:
                y = np.concatenate(parts); w = align_file(y, s, a)
                got = [kk for _, kk in w] if w and isinstance(w[0], list) else (list(range(n)) if w else None)
                ok = got == want; stats[(name, ok)] += 1
                if not ok and stats[(name, False)] <= 4: print(f"  {s}:{a} {name}: want {[q + 1 for q in want]} got {[q + 1 for q in got] if got else got}", flush=True)
                if ok and shift and w and isinstance(w[0], list):   # timing of the words heard after the pause
                    t0p, src0 = shift
                    second = w[[i for i in range(1, len(w)) if w[i][1] <= w[i - 1][1]][0]:]
                    for t, kk in second: terr.append(t - (t0p + ws[kk] - src0))
        print(f"surah {s}: " + ", ".join(f"{c}: {stats[(c, True)]}/{stats[(c, True)] + stats[(c, False)]}" for c in ("plain", "waqf", "back1", "back2", "back3", "twice")), flush=True)
    if terr: e = np.array(terr); print(f"word starts after the repeat: bias {np.median(e):+.3f}s |err| median {np.median(abs(e)):.3f} p90 {np.percentile(abs(e), 90):.3f}", flush=True)

def run_listen(rec, list_):
    """what the model hears in and around chosen ayahs of a finished mushaf (letters every 1 s, quiet stretches marked), next to the word times in use"""
    D = json.load(open(f"data/{rec}.json")); got = {}
    for sa in list_.split(","):
        s, a = map(int, sa.split(":")); e = D[str(s)]; F = e["fs"][e["f"][a - 1]] if "fs" in e else e; u = F["u"]
        if u not in got: got.clear(); got[u] = decode(get(u))
        x = got[u]; g = e["segs"][a - 1]; t0, t1 = max(0, g[0] - 6), min(len(x) / SR, g[1] + 6); xp = x[int(t0 * SR):int(t1 * SR)]
        em = emissions(xp); hyp, hf = greedy(em); rms = rms_frames(xp); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
        print(f"== {s}:{a} at {g[0]}-{g[1]}  " + " ".join(f"{w}@{t}" for w, t in zip(words(s, a), e["w"][a - 1])) + f"  r {[(t, k + 1) for t, k in ((e.get('r') or [[]] * 300)[a - 1] or [])]}", flush=True)
        for k in range(int(t1 - t0) + 1):
            q = rms[int(k * FPS):int((k + 1) * FPS)]
            print(f"  {t0 + k:7.1f} {'in ' if g[0] <= t0 + k < g[1] else '   '} quiet {np.mean(q < thr) if len(q) else 0:.1f}  " + "".join(c for c, f in zip(hyp, hf) if k <= f / FPS < k + 1), flush=True)

FATIHA = [norm(w) for a in range(1, 7) for w in QPC[0][a]]   # without its basmala (said silently in the Haram)

def files_of(rec):
    """the audio files of a finished mushaf -> [(key, url, [(surah, ayah), ...])]"""
    D = json.load(open(f"data/{rec}.json")); F = collections.OrderedDict()
    for s in sorted(D, key=int):
        e = D[s]
        for a, g in enumerate(e["segs"]):
            if g is None: continue
            u = e["fs"][e["f"][a]]["u"] if "fs" in e else e["u"]
            F.setdefault(u, []).append((int(s), a + 1))
    one = all("fs" not in e for e in D.values())   # one file per surah: its number is the surah's, minus one
    return D, [(f"{(v[0][0] - 1 if one else k):03d}", u, sorted(v, key=lambda sa: D[str(sa[0])]["segs"][sa[1] - 1][0])) for k, (u, v) in enumerate(F.items())]

def file_sound(rec, key, u):
    """letter probabilities and loudness of a file, kept in em/ so that a check can be run again without listening again"""
    os.makedirs("em", exist_ok=True); fn = f"em/{rec}_{key}.npz"
    if os.path.exists(fn):
        z = np.load(fn); return torch.from_numpy(z["em"].astype(np.float32)), z["rms"].astype(np.float32), float(z["dur"])
    x = decode(get(u)); em = emissions(x); rms = rms_frames(x)
    np.savez_compressed(fn, em=np.maximum(em.numpy(), -30).round(2).astype(np.float16), rms=rms, dur=len(x) / SR); return em, rms, len(x) / SR

WATCH = {}   # file key -> ayahs whose tries are printed (env WATCH="012:13-29,012:13-28")
for w_ in os.environ.get("WATCH", "").split(","):
    if w_: k_, a_ = w_.split(":"); WATCH.setdefault(k_, set()).add(tuple(map(int, a_.split("-"))))

FORCE = {"012": [(13, 29)]} if len(sys.argv) > 2 and sys.argv[2] == "yasser_juz" else {}

def run_check(rec, tag, nums):
    """Compare what is heard inside every ayah's cut with the ayah's own text (in the order its words are said to be read).
    Where they do not agree - an ayah read twice over the border of the next one, al-Fatihah of the next rak'ah or the next
    surah's basmala taken into the cut, a cut that ends early - the ayahs around it are laid out again together:
    their words in one row, pieces of sound between pauses going on, going back, or belonging to none of them.
    -> data/parts/<rec>__fix_<tag>.json {surah: {ayah: [cut, words, repeats]}}"""
    D, files = files_of(rec); out = {}; os.makedirs("data/parts", exist_ok=True); every = []
    for key, u, ays in [f_ for f_ in files if int(f_[0]) in nums]:
        t0 = time.time()
        try: em, rms, dur = file_sound(rec, key, u)
        except Exception as ex: print(key, "failed", ex, flush=True); continue
        z_ = np.load(f"em/{rec}_{key}.npz"); IDX = (z_["offs"], int(z_["sr"]), int(z_["size"])) if "offs" in z_ and len(z_["offs"]) > 100 else None
        T = em.shape[0]; thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5); hyp, hf = greedy(em); hf = np.array(hf); nfr = len(rms)
        heard = lambda t0_, t1_: hyp[int(np.searchsorted(hf, t0_ * FPS)):int(np.searchsorted(hf, t1_ * FPS))]
        ed = lambda a, b: edlib.align(a, b)["editDistance"] if a and b else max(len(a), len(b))
        cur = {}
        for s, a in ays:
            e = D[str(s)]; cur[(s, a)] = (e["segs"][a - 1], e["w"][a - 1], (e.get("r") or [[]] * 300)[a - 1] or [])
        def text(sa, r):
            W = words(*sa); return "".join(W[k] for _, k in r) if r else "".join(W)
        # al-Fatihah of a new rak'ah inside the file
        fat = []; F = "".join(FATIHA); i = 0
        while i < len(hyp) - 40:
            r = edlib.align(F, hyp[i:i + 400], mode="HW", task="locations")
            if r["editDistance"] <= .5 * len(F):
                a0, a1 = r["locations"][0]; f0, f1 = int(hf[i + a0]), int(hf[min(len(hf) - 1, i + a1)])
                if not fat or f0 > fat[-1][1]: fat.append((f0, f1, round(r["editDistance"] / len(F), 2)))
                i += a1 + 1
            else: i += 200
        fat = [q for q in fat if not any(s == 1 and cur[(s, a)][0][0] * FPS < q[1] and cur[(s, a)][0][1] * FPS > q[0] for s, a in ays)]
        if fat: print(f"{key}: al-Fatihah of another rak'ah at", [(round(a / FPS), round(b / FPS), d) for a, b, d in fat], flush=True)
        thin = lambda z: re.sub(r"(.)\1+", r"\1", re.sub(r"[مغ]{3,}", "", z))   # long echoes come out as rows of one letter
        spelled = lambda sa: (sa[1] == 1 or sa == (42, 2)) and norm(QPC[sa[0] - 1][sa[1] - 1][0]) in SPELL and len(QPC[sa[0] - 1][sa[1] - 1]) == 1   # alif lam mim ... alone: long drawn, heard badly
        def edge(X, H):   # letters off among the last 8 of the text, against the end of what is heard
            q = X[-8:]; return edlib.align(q[::-1], H[::-1], mode="SHW")["editDistance"] if H else len(q)
        def cost(sa, c):
            g, w, r = c[:3]; H = thin(heard(g[0] - .06, g[1] + .1)); X = thin(text(sa, r)); return ed(H, X), len(X), len(H)
        def ends_off(sa, c):   # (first letters, last letters) of the ayah that are not heard at the edges of the cut
            g, w, r = c[:3]; H = thin(heard(g[0] - .06, g[1] + .1)); X = thin(text(sa, r)); return edge(X[::-1], H[::-1]), edge(X, H)
        full_text = lambda i: thin("".join(words(*ays[i]))) if 0 <= i < len(ays) else ""
        def between(k, C, pen=True):   # letters heard after ayah k's cut and before the next one, that are no basmala, Fatihah, amin or second reading of the ayahs around
            g1 = C[ays[k]][0][1]; g2 = C[ays[k + 1]][0][0] if k + 1 < len(ays) else min(dur, g1 + 6)
            if any(a / FPS < g2 + 2 and b / FPS > g1 - 2 for a, b, _ in fat): return 0
            H = thin(heard(g1 + .1, g2 - .06)); best = len(H)
            if best < 4: return best
            for X in (["".join(BASMALA)] if k + 1 < len(ays) and ays[k + 1][1] == 1 else []) + ["امين", "اللهاكبر"] + (["صدقاللهالعظيم"] if k + 1 == len(ays) else []): best = min(best, max(0, ed(H, X) - int(.35 * len(X))))
            near = "".join(full_text(i) for i in range(k - 1, k + 3))
            return min(best, (2 + int(.3 * len(H)) if pen else 0) + max(0, edlib.align(H, near, mode="HW")["editDistance"] - int(.35 * len(H))))
        def safe(C, lo, hi_):   # a cut may only get shorter at a side where the ayah's own first (last) letters are heard
            for sa in ays[lo:hi_ + 1]:
                (a0, a1), (b0, b1) = cur[sa][0], C[sa][0]; e_ = ends_off(sa, C[sa]); m = .5 * min(8, len(full_text(ays.index(sa))))
                if (b0 > a0 + .6 and e_[0] > m) or (b1 < a1 - .6 and e_[1] > m): return False
            return True
        def to_quiet():   # a cut that stops while the voice goes on: let it run to the pause, if one comes before the next ayah
            for k, sa in enumerate(ays):
                g, w, r = cur[sa][:3]; nx = cur[ays[k + 1]][0][0] if k + 1 < len(ays) else dur; e = int((g[1] - .1) * FPS); f, q = e, 0
                if nx - g[1] < .35 or any(a / FPS < nx and b / FPS > g[1] for a, b, _ in fat): continue
                lim = min(nfr, int(nx * FPS) - 3, e + 5 * int(FPS))
                while f < lim and q < 8: q = q + 1 if rms[f] < thr else 0; f += 1
                if q < 8:   # the echo never dies down: a much softer stretch will do
                    f, q = e, 0
                    while f < lim and q < 8: q = q + 1 if rms[f] < .12 * np.percentile(rms[max(0, e - 100):e + 1], 75) else 0; f += 1
                en = round((f - q + 1) / FPS + .12, 2)
                if q >= 8 and en > g[1] + .3 and len(thin(heard(g[1], en))) <= 9:
                    print(f"   voice still running at the end: {sa[0]}:{sa[1]} {g} -> {en} (heard {heard(g[1], en)})", flush=True); cur[sa] = ([g[0], en], w, r); out.setdefault(str(sa[0]), {})[str(sa[1])] = cur[sa]
        def basmala_cut():   # the next surah's basmala inside the last ayah of a surah, or inside the first ayah after it
            for k in range(len(ays) - 1):
                (s1, a1), nx = ays[k], ays[k + 1]
                if nx[0] == s1 or nx[1] != 1 or nx[0] in (1, 9): continue
                g, w, r = cur[ays[k]][:3]; g2 = cur[nx][0]; B = "".join(BASMALA); i0 = int(np.searchsorted(hf, max(g[0], g[1] - 14) * FPS)); i1 = int(np.searchsorted(hf, min(g2[1], g2[0] + 12) * FPS)); H = hyp[i0:i1]
                if len(H) < 12: continue
                q = edlib.align(B, H, mode="HW", task="locations")
                if q["editDistance"] > .45 * len(B): continue
                b0, b1 = int(hf[i0 + q["locations"][0][0]]), int(hf[i0 + q["locations"][0][1]])
                if g[1] * FPS > b0 + 10:
                    pcs = [c for c in voiced_chunks(rms, thr, int(g[0] * FPS), b0 + 5, 8) if c[0] < b0 - 15]
                    en = min(pcs[-1][1] if pcs else b0 - 5, b0 - 3) / FPS + .1; ev = [e for e in r if e[0] < en - .1]; back = any(ev[i][1] <= ev[i - 1][1] for i in range(1, len(ev)))
                    if w[-1] >= en - .2:
                        nw = [build(ays[k], g[0] * FPS, en * FPS, always_force=True)] + [build(ays[k], g[0] * FPS, en * FPS, gb, ld, qm) for gb, ld, qm in ((-1.2, 1, QMIN), (-2.2, 3, 9))]
                        nw = min([z for z in nw if z] or [None], key=lambda z: cost(ays[k], z)[0] if z else 0)
                    else: nw = ([g[0], round(en, 2)], w, ev if back else [])
                    if nw:
                        print(f"   basmala of the next surah cut off: {s1}:{a1} {g} -> {nw[0]}", flush=True); cur[ays[k]] = nw; out.setdefault(str(s1), {})[str(a1)] = nw
                if g2[0] * FPS < b1 - 15:
                    nw = [build(nx, b1 + 3, g2[1] * FPS, always_force=True)] + [build(nx, b1 + 3, g2[1] * FPS, gb, ld, qm) for gb, ld, qm in ((-1.2, 1, QMIN), (-2.2, 3, 9))]
                    nw = min([z for z in nw if z] or [None], key=lambda z: cost(nx, z)[0] if z else 0)
                    if nw:
                        print(f"   basmala cut off in front: {nx[0]}:{nx[1]} {g2} -> {nw[0]}", flush=True); cur[nx] = nw; out.setdefault(str(nx[0]), {})[str(nx[1])] = nw
        def build(sa, f0, f1, garb=-1.2, loud=1, qm=QMIN, always_force=False):   # one ayah inside frames f0..f1
            W = words(*sa); f0, f1 = max(0, int(f0)), min(T, int(f1)); res = None if always_force else refine_repeats(em, rms, thr * loud, W, f0, f1, (), True, garb, qm)
            if res: ev, ends, last = res; stop = ends[-1]
            else:
                q = force(em, f0, f1, W)
                if not q: return None
                ev = [(f, i) for i, f in enumerate(q[0])]; stop = q[1][-1]
            f, qn = int(stop), 0
            while f < min(f1, nfr):
                qn = qn + 1 if rms[f] < thr else 0
                if qn >= 8: f = f - qn + 1; break
                f += 1
            st = max(f0 / FPS, ev[0][0] / FPS - .22); en = min(dur, f1 / FPS, max(f / FPS + .12, st + .3)); evs = [[round(max(st, x / FPS + LEAD), 2), k_] for x, k_ in ev]; fst = {}
            for t_, k_ in evs: fst.setdefault(k_, t_)
            if len(fst) < len(W): return None
            back = any(evs[i][1] <= evs[i - 1][1] for i in range(1, len(evs)))
            return ([round(st, 2), round(en, 2)], [fst[i] for i in range(len(W))], evs if back else [])
        def alone(k):   # the ayah looked for again by itself between its neighbours: one clean reading, or from there to the next ayah
            sa = ays[k]; lo_ = int(cur[ays[k - 1]][0][1] * FPS) if k else 0; hi = int(cur[ays[k + 1]][0][0] * FPS) if k + 1 < len(ays) else min(T, int(cur[sa][0][1] * FPS) + 300)
            i0, i1 = int(np.searchsorted(hf, lo_)), int(np.searchsorted(hf, hi)); H = hyp[i0:i1]; X = "".join(words(*sa)); res_ = []
            if len(H) < 3: return res_
            for q in edlib.align(X, H, mode="HW", task="locations")["locations"][:1]:
                a_, b_ = int(hf[i0 + (q[0] or 0)]), int(hf[i0 + q[1]]); s_ = max(lo_, a_ - 14); nxt = int(hf[i0 + q[1] + 1]) - 4 if i0 + q[1] + 1 < len(hf) else hi
                pc = [c for c in voiced_chunks(rms, thr, a_, hi, 8)]; stops = {min(hi, nxt), min(hi, b_ + 60)} | {min(hi, c[1] + 10) for c in pc if c[1] >= b_}
                for e_ in sorted(stops)[:6]:
                    if e_ - s_ < 10: continue
                    res_.append(build(sa, s_, e_, always_force=True))
                    for garb, loud, qm in ((-1.2, 1, QMIN), (-2.2, 3, 9)): res_.append(build(sa, s_, e_, garb, loud, qm))
            return [dict(cur, **{}) | {sa: r} for r in res_ if r]
        C0 = [cost(sa, cur[sa]) for sa in ays]; rate = [d / max(1, n) for d, n, _ in C0]; every += rate; med = float(np.median(rate))
        def odd():
            bad = []
            for k, sa in enumerate(ays):
                if spelled(sa): continue
                d, n, h = cost(sa, cur[sa]); g = cur[sa][0]; b = between(k, cur, False)
                if max(ends_off(sa, cur[sa])) >= .74 * min(8, n): bad.append(k); continue
                if d - med * n >= 6 + .1 * n or h - n >= 7 + .1 * n or b >= 4 or any(a / FPS < g[1] - .3 and b_ / FPS > g[0] + .3 for a, b_, _ in fat) \
                   or (k + 1 < len(ays) and ays[k + 1][0] != sa[0] and h - n >= 5): bad.append(k)
            return bad
        LONG = 170 * min(2.5, max(1, sum(cur[sa][0][1] - cur[sa][0][0] for sa in ays) / max(1, sum(len(''.join(words(*sa))) for sa in ays)) / .33))   # a slow (mujawwad) reading
        def lay(lo, hi_):
            """the ayahs lo..hi_ laid out again together -> timings of all ayahs, or None"""
            sub = ays[lo:hi_ + 1]; f0 = max(0, int(cur[sub[0]][0][0] * FPS) - 5 if lo else 0)
            f1 = min(nfr, int(cur[ays[hi_ + 1]][0][0] * FPS) - 2 if hi_ + 1 < len(ays) else int(cur[sub[-1]][0][1] * FPS) + 400)
            if lo: f0 = max(f0, int(cur[ays[lo - 1]][0][1] * FPS) - 3)
            skip = [(a - 25, b + 25) for a, b, _ in fat if b > f0 and a < f1]; res_ = []
            cross = [i for i, sa in enumerate(sub) if i and sa[1] == 1 and sa[0] not in (1, 9)]
            # in an echoing recording even true readings score low (less may be called 'no part of the ayah'), and its pauses are not silent
            for basm, garb, loud, qm in [(b_, g_, l_, q_) for b_ in ([True, False] if cross else [False]) for g_ in (-1.2, -2.2) for l_, q_ in ((1, QMIN), (3, 9))]:
                W, own = [], []
                for i, sa in enumerate(sub):
                    if basm and i in cross: W += BASMALA; own += [(-1, 0)] * len(BASMALA)
                    w = words(*sa); W += w; own += [(i, j) for j in range(len(w))]
                if len(W) > 150 or f1 - f0 > LONG * FPS: continue
                res = refine_repeats(em, rms, thr * loud, W, f0, f1, skip, True, garb, qm)
                if not res:
                    if key in WATCH and any(sa in WATCH[key] for sa in sub): print("      nothing laid:", sub, f0, f1, voiced_chunks(rms, thr, f0, f1), flush=True)
                    continue
                ev, ends, last = res; E_ = [(f, en, *own[k], c1) for (f, k), en, c1 in zip(ev, ends, last)]; runs = []
                for x in E_:
                    if runs and runs[-1][0][2] == x[2]: runs[-1].append(x)
                    else: runs.append([x])
                pick = {}
                for i, sa in enumerate(sub):
                    full = [r for r in runs if r[0][2] == i and {x[3] for x in r} == set(range(len(words(*sa))))]
                    if not full: break
                    pick[i] = full[-1]
                if len(pick) < len(sub):
                    if key in WATCH and any(sa in WATCH[key] for sa in sub): print("      no full reading:", sub, [[(x[2], x[3]) for x in r] for r in runs], flush=True)
                    continue
                new = dict(cur); prev_end = f0 / FPS
                for i, sa in enumerate(sub):
                    r = pick[i]; st = max(prev_end, r[0][0] / FPS - .22, 0); after = next((x[0] for x in E_ if x[0] > r[-1][0] and x[2] != i), None)
                    lim = after - 8 if after is not None else f1
                    for a, b, _ in fat:
                        if a > r[-1][0]: lim = min(lim, a - 8)
                    f, q = int(r[-1][1]), 0; en = None
                    while f < min(lim, nfr):
                        q = q + 1 if rms[f] < thr else 0
                        if q >= 8: en = (f - q + 1) / FPS; break
                        f += 1
                    en = en if en is not None else min(lim, nfr) / FPS
                    if r[-1][4] <= lim: en = max(en, r[-1][4] / FPS)     # up to the pause that ends this piece of sound
                    en += .12
                    if after is not None: en = min(en, max(st + .3, after / FPS - .15))
                    en = min(dur, max(en, st + .3)); evs = [[round(max(st, x[0] / FPS + LEAD), 2), x[3]] for x in r]; fst = {}
                    for t_, k_ in evs: fst.setdefault(k_, t_)
                    back = any(evs[k_][1] <= evs[k_ - 1][1] for k_ in range(1, len(evs)))
                    new[sa] = ([round(st, 2), round(en, 2)], [fst[k_] for k_ in range(len(fst))], evs if back else []); prev_end = round(en, 2)
                if any(spelled(sa) and (abs(new[sa][0][0] - cur[sa][0][0]) > .4 or abs(new[sa][0][1] - cur[sa][0][1]) > .4) for sa in sub): continue
                if key in WATCH and any(sa in WATCH[key] for sa in sub): print("      try", garb, loud, [(sa, new[sa][0], "r" * bool(new[sa][2]), cost(sa, new[sa])) for sa in sub], flush=True)
                res_.append((new, basm))
            return res_
        basmala_cut(); nfix = 0; tried = set(); looked = set()
        for round_ in range(4):
            changed = False
            for k in odd():
                looked.add(k); best = None
                for lo, hi_ in ((k, k), (k - 1, k), (k, k + 1), (k - 1, k + 1), (k - 1, k + 2), (k - 2, k + 1), (k, k + 3)):
                    lo, hi_ = max(0, lo), min(len(ays) - 1, hi_); key_ = (lo, hi_, tuple(tuple(cur[ays[i]][0]) for i in range(max(0, lo - 1), min(len(ays), hi_ + 2))))
                    if key_ in tried: continue
                    tried.add(key_); L_, H_ = max(0, lo - 1), min(len(ays) - 1, hi_ + 1)
                    tot = lambda C: sum(cost(ays[i], C[ays[i]])[0] + between(i, C) + sum(ends_off(ays[i], C[ays[i]])) for i in range(L_, H_ + 1))
                    old = tot(cur)
                    for new, basm, sure in [(c_, b_, lo < hi_) for c_, b_ in lay(lo, hi_)] + ([(c_, False, False) for c_ in alone(k)] if lo == hi_ else []):
                        if key in WATCH and ays[k] in WATCH[key] and lo == hi_: print("      alone", new[ays[k]][0], "r" * bool(new[ays[k]][2]), cost(ays[k], new[ays[k]]), between(k, new), ends_off(ays[k], new[ays[k]]), tot(new) - old, flush=True)
                        if not sure and not safe(new, lo, hi_): continue
                        c = tot(new)
                        if best is None or c - old < best[0]: best = (c - old, new, basm, lo, hi_, old)
                if best and best[0] <= -4:
                    nfix += 1; changed = True; ch = []
                    for sa in ays[best[3]:best[4] + 1]:
                        o, nw = cur[sa], best[1][sa]
                        if abs(o[0][0] - nw[0][0]) > .25 or abs(o[0][1] - nw[0][1]) > .25 or len(o[2]) != len(nw[2]):
                            out.setdefault(str(sa[0]), {})[str(sa[1])] = nw[:3]; ch.append(f"{sa[0]}:{sa[1]} {o[0]}{'r' if o[2] else ''} -> {nw[0]}{'r' if nw[2] else ''}")
                            cur[sa] = nw
                    print(f"   fixed ({best[5]} -> {best[5] + best[0]} letters off{', basmala between' if best[2] else ''}): " + "; ".join(ch), flush=True)
            if not changed: break
        for sa in FORCE.get(key, ()):      # told by hand: this ayah starts after a second reading of the one before
            k = ays.index(sa); c = [n_[sa] for n_, _ in lay(k - 1, k) if n_[sa][0][0] > cur[sa][0][0] + 1]
            if c: nw = min(c, key=lambda z: cost(sa, z)[0]); print("   by hand:", sa, cur[sa][0], "->", nw[0], cost(sa, cur[sa]), cost(sa, nw), flush=True); cur[sa] = nw; out.setdefault(str(sa[0]), {})[str(sa[1])] = nw
        to_quiet(); still = []
        for k, sa in enumerate(ays):
            d, n, h = cost(sa, cur[sa]); b = between(k, cur, False); eo = ends_off(sa, cur[sa])
            if not spelled(sa) and (d - med * n >= 7 + .12 * n or b >= 4 or max(eo) >= .74 * min(8, n)): still.append((sa, d, n, h, f'{b} edges {eo}'))
        print(f"{key}: {len(ays)} ayahs {ays[0]}-{ays[-1]}, letters off {med:.2f} (median), looked at again {len(looked)}, fixed {nfix}, still odd {[(f'{sa[0]}:{sa[1]}', d, n, h, b) for sa, d, n, h, b in still]} ({time.time() - t0:.0f}s)", flush=True)
        for sa, d, n, h, b in still[:30]:
            g = cur[sa][0]; print(f"      {sa[0]}:{sa[1]} {g} text {text(sa, cur[sa][2])[:300]} | heard {heard(g[0] - .06, g[1] + .1)[:400]} | before {heard(g[0] - 5, g[0])} | then {heard(g[1] + .1, g[1] + 4)[:30]}", flush=True)
        if IDX and any(ent.get("b") for ent in (D[str(ays[0][0])],)):   # byte ranges of the new cuts
            for s_, d_ in out.items():
                for a_ in d_:
                    if (int(s_), int(a_)) in cur: d_[a_] = list(d_[a_][:3]) + [byte_range(*IDX, d_[a_][0])]
        json.dump(out, open(f"data/parts/{rec}__fix_{tag}.json", "w"), separators=(",", ":"))
    if every: print(f"ALL {len(every)} ayahs: share of letters off, median {np.median(every):.2f} p90 {np.percentile(every, 90):.2f} p99 {np.percentile(every, 99):.2f}", flush=True)
    json.dump(out, open(f"data/parts/{rec}__fix_{tag}.json", "w"), separators=(",", ":"))

if MODE == "surah": run_surah(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "juz": run_juz(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "audit": run_audit(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "enh": run_enh(sys.argv[2], [int(v) for v in sys.argv[3].split(",") if v])
elif MODE == "hyp": run_hyp(sys.argv[2], [int(v) for v in sys.argv[3].split(",") if v])
elif MODE == "check": run_check(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "listen": run_listen(sys.argv[2], sys.argv[3])
elif MODE == "head": run_head(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "ayah": run_ayah(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "reptest": run_reptest(int(sys.argv[2]), [int(v) for v in sys.argv[3].split(",") if v], int(sys.argv[4]) if len(sys.argv) > 4 else 40)
elif MODE == "calib": run_calib(int(sys.argv[2]), [int(v) for v in sys.argv[3].split(",") if v])
