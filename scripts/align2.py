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
import html, json, os, re, subprocess, sys, time, urllib.request, concurrent.futures as cf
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
def words(s, a): return [norm(w) for w in QPC[s - 1][a - 1]]
BASMALA = [norm(w) for w in QPC[0][0]]

def get(url, tries=4):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()
        except Exception as e:
            if k == tries - 1: raise
            time.sleep(3 * (k + 1))
def decode(data):
    """decode from a file, not a pipe: m4a/mp4 files need to be seekable"""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".audio") as f:
        f.write(data); f.flush()
        x = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f.name, "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                         capture_output=True, check=True).stdout, np.float32).copy()
    if len(x) < SR // 2: raise ValueError("decoded audio is empty")
    return x

@torch.inference_mode()
def emissions(x):
    """log-probabilities, FPS frames per second; 30 s windows that overlap by 5 s on each side"""
    T = max(1, int(round(len(x) / SR * FPS))); out = torch.empty(T, len(vocab)); hop, ctx = 20 * SR, 5 * SR; start = 0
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

def refine_repeats(em, rms, thr, W, f0, f1):
    """Waqf inside an ayah: after a waqf hasan or kafi the reciter often goes back a few words (i'adah).
    The ayah's audio is split at its pauses, each piece is matched to the words it reads, and if a piece
    starts at a word already read, the ayah gets a list of (frame, word) events that goes back.
    Returns (events, last frame) or None when nothing was repeated."""
    ch = voiced_chunks(rms, thr, f0, f1)
    if len(ch) < 2: return None
    n = len(W); R = "".join(W)
    if not R: return None
    offs = np.cumsum([0] + [len(w) for w in W])
    word_at = lambda c: int(min(n - 1, max(0, np.searchsorted(offs, c, side="right") - 1)))
    spans, prev = [], -1
    for c0, c1 in ch:
        hyp, _ = greedy(em[c0:c1])
        if len(hyp) < 3: continue
        r = edlib.align(hyp, R, mode="HW", task="locations")
        if r["editDistance"] < 0 or r["editDistance"] > .45 * len(hyp): continue
        best = None
        for s0, e0 in r["locations"]:  # equally good places: the one closest to, and not after, the next unread word
            i, j = word_at(s0), word_at(e0)
            key = (i <= prev + 1, i if i <= prev + 1 else -i)
            if best is None or key > best[0]: best = (key, i, j)
        _, i, j = best
        if i > prev + 1: i = prev + 1                       # never skip words
        if i <= prev and (len(hyp) < 5 or r["editDistance"] > .3 * len(hyp)): i = prev + 1  # a repeat must be heard clearly
        if i > n - 1: continue
        j = max(j, i); spans.append((c0, c1, i, j)); prev = max(prev, j)
    if not spans or prev < n - 2: return None
    if not any(sp[2] <= max(x[3] for x in spans[:k]) for k, sp in enumerate(spans) if k): return None
    ev = []
    for c0, c1, i, j in spans:
        res = force(em, max(0, c0 - 4), min(em.shape[0], c1 + 4), W[i:j + 1])
        if res is None: return None
        ev += [(f, i + k) for k, f in enumerate(res[0])]
    ev.sort()
    return ev, spans[-1][1]

def mp3_index(data):
    """byte offset of every MPEG-1 Layer III frame, and the sample rate"""
    pos = 0
    if data[:3] == b"ID3":
        pos = 10 + ((data[6] & 127) << 21 | (data[7] & 127) << 14 | (data[8] & 127) << 7 | (data[9] & 127)) + (10 if data[5] & 16 else 0)
    BR = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; SRS = [44100, 48000, 32000]
    def hdr(p):
        if p + 4 > len(data): return None
        h = int.from_bytes(data[p:p + 4], "big")
        if (h >> 21) & 0x7FF != 0x7FF or (h >> 19) & 3 != 3 or (h >> 17) & 3 != 1: return None
        bi, si = (h >> 12) & 15, (h >> 10) & 3
        if bi in (0, 15) or si == 3: return None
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

def align_surah(x, s):
    n = len(QPC[s - 1]); W = [words(s, a) for a in range(1, n + 1)]
    em = emissions(x); T = em.shape[0]; dur = len(x) / SR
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
    starts, ends, scores = [], [], []; prev = 0; nchunks = 1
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
        starts, ends, scores, nchunks = place_v4(em, W, anchors)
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

def src_surah(rec, s):
    if rec == "usama": return f"https://media.way2quran.com/osama-muhammad-abu-zaid/hafs-an-asim/{s:03d}.mp3", True
    if rec == "yasser_saudi": return json.load(open("data/yasser_saudi.json"))[str(s)]["u"], False
    if rec == "bandar": return f"https://cdn.mp3quran.net/audio/bandar-baleela/r1/{s:03d}.mp3", True
    if rec == "husary_iza3a": return f"https://download.quranicaudio.com/quran/mahmood_khaleel_al-husaree_iza3a/{s:03d}.mp3", True
    raise SystemExit("unknown reciter " + rec)

def describe(url, data):
    """how the file is encoded and whether a browser may read it (CORS), printed once per job"""
    offs, sr = mp3_index(data); sizes = {offs[i + 1] - offs[i] for i in range(min(len(offs) - 1, 3000))}
    tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI") if t in data[:20000]]
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"Origin": "https://mirdat.github.io", "User-Agent": "Mozilla/5.0"}), timeout=30)
        acao = r.headers.get("Access-Control-Allow-Origin")
    except Exception as e: acao = f"? {e}"
    print(f"format: {'VBR' if len(sizes) > 3 else 'CBR'} ({len(sizes)} frame sizes), header {tag or 'none'}, sample rate {sr}, CORS {acao}", flush=True)

def run_surah(rec, tag, surahs):
    out = {}; os.makedirs("data/parts", exist_ok=True); first = True
    for s in surahs:
        t0 = time.time()
        try:
            url, ranges = src_surah(rec, s); data = get(url); x = decode(data)
            if first: describe(url, data); first = False
            segs, wt, sc, sim, rp = align_surah(x, s)
            e = {"u": url, "segs": segs, "w": wt, "q": round(float(np.mean(sc)), 3), "sim": round(sim, 3), "dur": round(len(x) / SR, 2)}
            if rp: e["r"] = rp
            if ranges:
                offs, sr = mp3_index(data); fd = 1152 / sr; b = []
                for st, en in segs:
                    k0 = max(0, int(st / fd) - 3); k1 = min(len(offs), int(np.ceil(en / fd)) + 2)
                    b.append([offs[k0], offs[k1] if k1 < len(offs) else len(data), round(k0 * fd, 4)])
                e["b"] = b; e["frames"] = len(offs); e["dur"] = round(len(x) / SR, 2)
            out[str(s)] = e
            low = [i + 1 for i, q in enumerate(sc) if q < .35]
            print(s, "ok q", e["q"], "sim", e["sim"], "low ayahs", low[:20], f"{time.time() - t0:.0f}s for {len(x) / SR:.0f}s audio", flush=True)
        except Exception as ex:
            import traceback; traceback.print_exc(); print(s, "failed", ex, flush=True)
        json.dump(out, open(f"data/parts/{rec}__{tag}.json", "w"), separators=(",", ":"))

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

if MODE == "surah": run_surah(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "ayah": run_ayah(sys.argv[2], sys.argv[3], [int(v) for v in sys.argv[4].split(",") if v])
elif MODE == "calib": run_calib(int(sys.argv[2]), [int(v) for v in sys.argv[3].split(",") if v])
