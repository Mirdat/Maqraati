"""Precise ayah and word timings by listening to the recitation.
1) A wav2vec2 Arabic speech model turns the audio into letters with times (CTC).
2) The heard letters are matched to the Quran text with edlib (global sequence alignment).
3) Each ayah is then re-aligned on its own with CTC forced alignment for exact word times.
Output: data/parts/<tag>.json = {"<surah>": {"u":url,"segs":[[st,en]..],"w":[[word starts]..]}}"""
import json, re, subprocess, sys, os, urllib.request, unicodedata
import numpy as np, torch, torchaudio, edlib
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

TAG, SURAHS, REC = sys.argv[1], [int(x) for x in sys.argv[2].split(",") if x], sys.argv[3]
def src_url(s):
    if REC == "yasser_saudi": return json.load(open("data/yasser_saudi.json"))[str(s)]["u"]
    if REC == "usama": return f"https://media.way2quran.com/osama-muhammad-abu-zaid/hafs-an-asim/{s:03d}.mp3"
    raise SystemExit("unknown reciter " + REC)
Q = json.load(open("quran.json"))
MODEL = "jonatasgrosman/wav2vec2-large-xlsr-53-arabic"
proc = Wav2Vec2Processor.from_pretrained(MODEL); model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()
torch.set_num_threads(os.cpu_count() or 2)
vocab = proc.tokenizer.get_vocab(); inv = {v: k for k, v in vocab.items()}
BLANK = proc.tokenizer.pad_token_id; SEP = vocab.get("|")
SR = 16000; FPS = 50.0  # wav2vec2 frame = 20 ms

MAP = {"ٱ": "ا", "أ": "ا", "إ": "ا", "آ": "ا", "ٰ": "ا", "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه"}
def norm_word(t):
    out = []
    for ch in t:
        if ch in vocab: out.append(ch); continue
        m = MAP.get(ch)
        if m and m in vocab: out.append(m)
    return "".join(out)

def words_of(s, a):
    return [t for t in Q["t"][s - 1][a - 1].split() if re.search(r"[\u0621-\u064A]", t)]

def load_audio(url):
    data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()
    open("/tmp/a", "wb").write(data)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "/tmp/a", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

@torch.inference_mode()
def emissions(x):
    out = []; step = SR * 20
    for i in range(0, len(x), step):
        chunk = x[i:i + step]
        if len(chunk) < 400: break
        inp = proc(chunk, sampling_rate=SR, return_tensors="pt").input_values
        lp = torch.log_softmax(model(inp).logits[0], -1)
        n = int(round(len(chunk) / SR * FPS)); lp = lp[:n] if lp.shape[0] >= n else torch.cat([lp, lp[-1:].repeat(n - lp.shape[0], 1)])
        out.append(lp)
    return torch.cat(out)

def greedy(em):
    ids = em.argmax(-1).tolist(); chars, frames = [], []; prev = None
    for f, i in enumerate(ids):
        if i != prev and i != BLANK and i != SEP:
            c = inv[i]
            if len(c) == 1: chars.append(c); frames.append(f)
        prev = i
    return "".join(chars), frames

def word_times_forced(em, f0, f1, wl):
    """CTC forced alignment of one ayah's words inside frames [f0,f1). Returns start/end frame per word."""
    toks = []; owner = []
    for wi, w in enumerate(wl):
        for ch in w: toks.append(vocab[ch]); owner.append(wi)
    if not toks or f1 - f0 < len(toks) + 2: return None
    seg = em[f0:f1].unsqueeze(0)
    ali, _ = torchaudio.functional.forced_align(seg, torch.tensor([toks], dtype=torch.int32), blank=BLANK)
    spans = torchaudio.functional.merge_tokens(ali[0], torch.zeros(ali.shape[1]), blank=BLANK)
    if len(spans) != len(toks): return None
    st = [None] * len(wl); en = [None] * len(wl)
    for sp, wi in zip(spans, owner):
        if st[wi] is None: st[wi] = f0 + sp.start
        en[wi] = f0 + sp.end
    return st, en

def do_surah(s):
    url = src_url(s); x = load_audio(url); dur = len(x) / SR
    em = emissions(x); T = em.shape[0]
    hyp, hf = greedy(em)
    n = Q["s"][s - 1][3]
    W = [[norm_word(w) for w in words_of(s, a)] for a in range(1, n + 1)]
    ref = []; ref_word = []
    for a, wl in enumerate(W):
        for wi, w in enumerate(wl):
            for ch in w: ref.append(ch); ref_word.append((a, wi))
    ref_s = "".join(ref)
    r = edlib.align(ref_s, hyp, mode="HW", task="path")
    cig = re.findall(r"(\d+)([=XIDM])", r["cigar"]); qi, ti = 0, r["locations"][0][0]
    ref_frame = [None] * len(ref_s)
    for num, op in cig:
        num = int(num)
        for _ in range(num):
            if op in "=XM": ref_frame[qi] = hf[ti]; qi += 1; ti += 1
            elif op == "I": qi += 1          # in reference, not heard
            elif op == "D": ti += 1          # heard, not in reference
    known = [i for i, f in enumerate(ref_frame) if f is not None]
    ref_frame = np.interp(np.arange(len(ref_s)), known, [ref_frame[i] for i in known]).tolist()
    # rough word starts/ends from the global match
    ws = {}; we = {}
    for i, (a, wi) in enumerate(ref_word):
        ws.setdefault((a, wi), ref_frame[i]); we[(a, wi)] = ref_frame[i]
    starts, ends = [], []
    for a, wl in enumerate(W):
        starts.append([ws[(a, wi)] for wi in range(len(wl))]); ends.append([we[(a, wi)] for wi in range(len(wl))])
    # refine each ayah with forced alignment in a window around the rough position
    for a, wl in enumerate(W):
        f0 = int(max(0, starts[a][0] - 25)); f1 = int(min(T, ends[a][-1] + 40))
        try: res = word_times_forced(em, f0, f1, wl)
        except Exception as e: print('  forced fail', a + 1, e); res = None
        if res: starts[a], ends[a] = res
    # loudness per 20 ms frame, to find where the voice really stops (long madd at the end of an ayah)
    hop = SR // 50; nfr = len(x) // hop
    rms = np.sqrt(np.mean(x[:nfr * hop].reshape(nfr, hop) ** 2, axis=1) + 1e-12)
    loud = np.percentile(rms, 75); thr = max(loud * .07, np.percentile(rms, 8) * 2.5)
    def voice_end(f, limit):
        f = int(f); limit = int(min(limit, nfr)); quiet = 0
        while f < limit:
            quiet = quiet + 1 if rms[f] < thr else 0
            if quiet >= 8: return (f - quiet + 1) / FPS
            f += 1
        return limit / FPS
    segs = []; wtimes = []
    for a in range(n):
        nxt = starts[a + 1][0] if a + 1 < n else nfr
        st = starts[a][0] / FPS - .12; en = voice_end(ends[a][-1], nxt - 3) + .12
        if a > 0: st = max(st, segs[-1][1] - .05) if st < segs[-1][1] else st
        if a + 1 < n: en = min(en, starts[a + 1][0] / FPS - .02)
        st = max(0, st); en = min(dur, max(en, st + .3))
        if a > 0 and st < segs[-1][1]: segs[-1][1] = st
        segs.append([round(st, 3), round(en, 3)])
        wtimes.append([round(f / FPS, 3) for f in starts[a]])
    return {"u": url, "segs": segs, "w": wtimes, "score": round(1 - r["editDistance"] / max(1, len(ref_s)), 3)}

os.makedirs("data/parts", exist_ok=True); out = {}
for s in SURAHS:
    try:
        out[str(s)] = do_surah(s); print(s, "ok", out[str(s)]["score"], flush=True)
    except Exception as e:
        import traceback; traceback.print_exc(); print(s, "failed", e, flush=True)
    json.dump(out, open(f"data/parts/{REC}__{TAG}.json", "w"), separators=(",", ":"))
