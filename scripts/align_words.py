"""Word-by-word timing for full-surah recordings (Yasser Ad-Dosari, Saudi Center).

For each surah: download the recording, run an Arabic wav2vec2 CTC model over it,
then force-align the exact Quran text letter by letter (Viterbi), window by window.
From the alignment we get:
  * the start time of every word, one per mushaf word glyph (null for ۞ / ۩),
  * the ayah cuts: each ayah starts where its first word's sound begins and ends
    where its last word's sound fades out (energy), never overlapping a neighbour.

usage: python3 scripts/align_words.py SURAHS OUTDIR     (SURAHS like "1,36,112" or "all")
writes OUTDIR/<s>.json = {"segs": [[st,en],...], "w": [[start|null,...],...],
                          "b": [st,en] | null, "conf": [...], "u": url}
"""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qtext

MODEL = os.environ.get("ALIGN_MODEL", "jonatasgrosman/wav2vec2-large-xlsr-53-arabic")
SR, HOP = 16000, 320            # 50 frames per second
FPS = SR / HOP
JBACK, JPEN = 12, 20.0          # repeats: how far back (words) and what it costs
GPEN = 0.25                     # garbage (unknown speech / silence) cost per frame vs. best token

arg, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SURAHS = list(range(1, 115)) if arg == "all" else [int(x) for x in arg.split(",") if x.strip()]
SRC = json.load(open(os.path.join(qtext.ROOT, "data/yasser_saudi.json")))

import torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
torch.set_num_threads(os.cpu_count() or 4)
proc = Wav2Vec2Processor.from_pretrained(MODEL)
model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()
VOCAB = proc.tokenizer.get_vocab()
BLANK = VOCAB.get(proc.tokenizer.pad_token, 0)
SEP = VOCAB.get("|", VOCAB.get(" "))
FALLBACK = {"ٱ": "ا", "آ": "ا", "أ": "ا", "إ": "ا", "ؤ": "و", "ئ": "ي", "ى": "ي", "ة": "ه", "ء": ""}
print("model", MODEL, "vocab", len(VOCAB), "blank", BLANK, "sep", SEP, flush=True)


def ids(text):
    out = []
    for ch in text:
        if ch == " ":
            if SEP is not None: out.append(SEP)
            continue
        c = ch if ch in VOCAB else FALLBACK.get(ch, "")
        if c and c in VOCAB: out.append(VOCAB[c])
    return out


def load(url):
    path = "/tmp/align.audio"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Maqraati builder)"})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: open(path, "wb").write(r.read())
            break
        except Exception as e:
            if k == 3: raise
            print("  download retry", e, flush=True); time.sleep(10)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def emissions(x):
    T = int(np.ceil(len(x) / HOP)); E = np.full((T, len(VOCAB)), -30.0, np.float32)
    E[:, BLANK] = 0.0
    CH, CTX = 20 * SR, 1 * SR
    for s0 in range(0, len(x), CH):
        a = max(0, s0 - CTX); b = min(len(x), s0 + CH + CTX)
        seg = x[a:b]
        if len(seg) < 800: continue
        seg = (seg - seg.mean()) / np.sqrt(seg.var() + 1e-7)
        with torch.inference_mode():
            lp = torch.log_softmax(model(torch.from_numpy(seg)[None]).logits[0], -1).numpy()
        f0 = a // HOP
        lo, hi = s0 // HOP, min(T, (s0 + CH) // HOP)
        for j in range(lp.shape[0]):
            F = f0 + j
            if lo <= F < hi: E[F] = lp[j]
    return E


def rms(x):
    F = len(x) // HOP
    return np.sqrt((x[:F * HOP].reshape(F, HOP) ** 2).mean(1) + 1e-12)


def viterbi(E, labels, wfirst=(), wlast=(), wunit=()):
    """E: (T,V) log-probs. labels: token ids. Garbage allowed before the first and after the last token.
    wfirst/wlast: label index of each word's first/last letter. The reciter may go back and repeat
    words (stop, breathe, restart a few words earlier): from the end of word j the path may jump
    back to the start of word i (i <= j < i + JBACK) at a cost of JPEN.
    Returns (score, path, jumped): path[t] = label index at frame t (-1 blank/garbage),
    jumped[t] = True where a repeat starts."""
    T, L = E.shape[0], len(labels)
    ext = np.full(2 * L + 1, BLANK); ext[1::2] = labels; S = len(ext)
    g = E.max(1) - GPEN
    NS = S + 2                       # 0 = G0, 1..S = ext, S+1 = G1
    allow2 = np.zeros(NS, bool)
    for k in range(3, S, 2):
        allow2[1 + k] = ext[k] != ext[k - 2]
    allow2[2] = True; allow2[S + 1] = True
    emit_idx = np.concatenate([[0], ext, [0]])
    NEG = -1e30
    nw = len(wfirst)
    tgt = np.array([2 * f + 2 for f in wfirst], int)        # state of a word's first letter
    lst = np.array([2 * l + 2 for l in wlast], int)         # state of a word's last letter
    P = np.full(NS, NEG); P[0] = g[0]; P[1] = E[0, ext[0]]; P[2] = E[0, ext[1]]
    BP = np.zeros((T, NS), np.int8)
    BPS = np.zeros((T, max(1, nw)), np.int32)
    ar = np.arange(NS)
    wu = np.array(wunit if len(wunit) else [0] * nw)
    same = [wu[:nw - d] == wu[d:] for d in range(min(JBACK, nw))]   # repeats stay inside one ayah
    for t in range(1, T):
        m1 = np.empty(NS); m1[0] = NEG; m1[1:] = P[:-1]
        m2 = np.full(NS, NEG); m2[2:] = np.where(allow2[2:], P[:-2], NEG)
        m1[S + 1] = P[S]             # G1 <- final blank
        m2[S + 1] = P[S - 1]         # G1 <- last label
        stk = np.stack([P, m1, m2]); c = stk.argmax(0); best = stk[c, ar]
        c[0] = 0; best[0] = P[0]
        best[S + 1] = max(P[S + 1], P[S], P[S - 1])
        c[S + 1] = [P[S + 1], P[S], P[S - 1]].index(best[S + 1])
        if nw > 1:
            e1, e2 = P[lst], P[lst + 1]
            endv = np.maximum(e1, e2); src = np.where(e1 >= e2, lst, lst + 1)
            J = np.full(nw, NEG); JS = np.zeros(nw, int)
            for d in range(min(JBACK, nw)):
                v = np.full(nw, NEG); v[:nw - d] = np.where(same[d], endv[d:], NEG)
                sv = np.zeros(nw, int); sv[:nw - d] = src[d:]
                m = v > J; J[m] = v[m]; JS[m] = sv[m]
            J -= JPEN
            m = J > best[tgt]
            if m.any():
                best[tgt[m]] = J[m]; c[tgt[m]] = 3; BPS[t, m] = JS[m]
        em = E[t, emit_idx]; em[0] = g[t]; em[S + 1] = g[t]
        P = best + em; BP[t] = c
    ends = [S + 1, S, S - 1]; j = max(ends, key=lambda k: P[k]); score = P[j]
    path = np.full(T, -1); jumped = np.zeros(T, bool)
    widx = {int(s): i for i, s in enumerate(tgt)}
    for t in range(T - 1, -1, -1):
        if 1 <= j <= S and (j - 1) % 2 == 1: path[t] = (j - 1) // 2
        if t == 0: break
        c = BP[t, j]
        if c == 3: jumped[t] = True; j = int(BPS[t, widx[j]])
        elif j == S + 1: j = [S + 1, S, S - 1][c]
        else: j -= int(c)
    return score, path, jumped


def build(s, with_basmala):
    """units: list of ayahs; each = list of words; each word = (glyph index or None, token ids)."""
    units = []
    if with_basmala:
        units.append(("b", [(None, ids(w)) for w in qtext.BASMALA]))
    for a in range(1, len(qtext.Q["t"][s - 1]) + 1):
        ws = []
        for gi, (k, w) in enumerate(qtext.words(s, a)):
            if k: ws.append((gi, ids(qtext.spoken(w, qtext.is_muqattaat(s, a, gi, w)))))
        units.append((a, ws))
    return units


def flat(units):
    labels, owner = [], []          # owner[i] = (unit index, word index)
    wfirst, wlast, wunit = [], [], []
    for ui, (_, ws) in enumerate(units):
        for wi, (_, tk) in enumerate(ws):
            if labels and SEP is not None: labels.append(SEP); owner.append(None)
            wfirst.append(len(labels)); wunit.append(ui)
            for t in tk: labels.append(t); owner.append((ui, wi))
            wlast.append(len(labels) - 1)
    return labels, owner, wfirst, wlast, wunit


def align_window(E, f0, f1, units):
    labels, owner, wfirst, wlast, wunit = flat(units)
    sc, path, jumped = viterbi(E[f0:f1], labels, wfirst, wlast, wunit)
    res = {}                         # (ui,wi) -> [first frame, last frame, sum lp, n, [visit frames]]
    cur = None
    for t, li in enumerate(path):
        if li < 0 or owner[li] is None: continue
        r = res.setdefault(owner[li], [t + f0, t + f0, 0.0, 0, []])
        if owner[li] != cur or jumped[t]: r[4].append(t + f0); cur = owner[li]
        r[1] = t + f0; r[2] += E[t + f0, labels[li]]; r[3] += 1
    return sc, res


def run_surah(s):
    url = SRC[str(s)]["u"]
    t0 = time.time(); x = load(url); dur = len(x) / SR
    E = emissions(x); R = rms(x); T = E.shape[0]
    print(f"{s}: {dur:.0f}s audio, emissions in {time.time() - t0:.0f}s", flush=True)
    so = np.sort(R); floor, med = so[int(.08 * (len(so) - 1))], so[int(.5 * (len(so) - 1))]
    thr = floor + (med - floor) * .18
    n = len(qtext.Q["t"][s - 1])
    rate = 12.0                      # frames per label (murattal ~0.25 s per letter), adapted as we go
    est = lambda us: sum(len(flat([u])[0]) + 1 for u in us) * rate

    # first window decides whether the recording starts with the basmala
    cand = [False] if s in (1, 9) else [True, False]
    plain = build(s, False)
    k = 0
    while k < len(plain) - 1 and est(plain[:k + 1]) < 1500: k += 1
    W0 = min(T, int(est(plain[:k + 1]) * 1.5 + 1200))   # same frames for both, so scores compare
    best = None
    for wb in cand:
        units = build(s, wb)
        sc, res = align_window(E, 0, W0, units[:k + 1 + (1 if wb else 0)])
        print(f"  basmala={wb}: score {sc:.1f}", flush=True)
        if best is None or sc > best[0]: best = (sc, wb, units)
    _, has_b, units = best
    words = {}                       # (ui,wi) -> [first, last, sumlp, n]
    a, start = 0, 0
    while a < len(units):
        b = a
        while b < len(units) - 1 and est(units[a:b + 1]) < 1500: b += 1
        W = int(est(units[a:b + 1]) * 1.5 + 750)
        commit = b if (b == len(units) - 1 or b == a) else b - 1
        while True:
            f1 = min(T, start + W)
            sc, res = align_window(E, start, f1, units[a:b + 1])
            last = max((r[1] for k, r in res.items() if k[0] == commit - a), default=f1)
            if f1 >= T or f1 - last > 150: break
            W = int(W * 1.5)         # the text we keep ran into the window end: widen and retry
        for (ui, wi), r in res.items():
            if ui + a <= commit: words[(ui + a, wi)] = r
        if commit == len(units) - 1: break
        # next window starts right after the last committed sound; the silence (or anything
        # unexpected) before the next ayah is taken by the garbage state
        start = max(r[1] for (ui, wi), r in res.items() if ui + a == commit) + 1
        span = [words[k] for k in words if k[0] >= a and k[0] <= commit]
        nl = sum(len(flat([u])[0]) for u in units[a:commit + 1])
        fr = max(r[1] for r in span) - min(r[0] for r in span)
        if nl > 20: rate = max(3.0, min(20.0, 0.5 * rate + 0.5 * fr / nl))
        a = commit + 1

    # per ayah: first/last label frame → sound onset/offset by energy → cuts
    off = 1 if has_b else 0
    first = [min(words[(ui, wi)][0] for wi in range(len(units[ui][1]))) for ui in range(len(units))]
    lastf = [max(words[(ui, wi)][1] for wi in range(len(units[ui][1]))) for ui in range(len(units))]
    on, of = [], []
    for ui in range(len(units)):
        lo = lastf[ui - 1] + 1 if ui else 0
        f = first[ui]
        while f > lo and f > first[ui] - 50 and R[f - 1] >= thr: f -= 1
        on.append(f)
    for ui in range(len(units)):
        hi = on[ui + 1] - 1 if ui + 1 < len(units) else len(R) - 1
        f = lastf[ui]
        while f < hi and f < lastf[ui] + 125 and R[f + 1] >= thr: f += 1
        of.append(f)
    segs, wst, conf, rep = [], [], [], {}
    for ui in range(off, len(units)):
        st = on[ui] / FPS - .08
        if ui > 0: st = max(st, (of[ui - 1] + 1) / FPS)
        en = (of[ui] + 1) / FPS + .15
        if ui + 1 < len(units): en = min(en, on[ui + 1] / FPS - .08)
        en = max(en, (lastf[ui] + 1) / FPS)
        segs.append([round(max(0, st), 2), round(min(dur, en), 2)])
        a_ = units[ui][0]
        row = [None] * (len(qtext.words(s, a_)))
        for wi, (gi, _) in enumerate(units[ui][1]):
            r = words[(ui, wi)]
            row[gi] = round(max(segs[-1][0], (r[0] - 1) / FPS), 2)
        wst.append(row)
        ev = sorted((v, gi) for wi, (gi, _) in enumerate(units[ui][1]) for v in words[(ui, wi)][4])
        rep[str(len(wst))] = [[round(max(segs[-1][0], (v - 1) / FPS), 2), gi] for v, gi in ev] \
            if len(ev) > len(units[ui][1]) else None
        if rep[str(len(wst))] is None: del rep[str(len(wst))]
        lps = [words[(ui, wi)][2] / max(1, words[(ui, wi)][3]) for wi in range(len(units[ui][1]))]
        conf.append(round(float(np.mean(lps)), 2))
    # independent re-check: align every ayah again on its own, in a window around its cut,
    # and record how far the word starts move (big moves = look at this ayah)
    chk = []
    for ui in range(off, len(units)):
        _, r2 = align_window(E, max(0, first[ui] - 15), min(T, lastf[ui] + 15), [units[ui]])
        dif = [abs(r2[(0, wi)][0] - words[(ui, wi)][0]) / FPS for wi in range(len(units[ui][1])) if (0, wi) in r2]
        chk.append(round(max(dif), 2) if dif else 9.0)
    inv = {v: k for k, v in VOCAB.items()}
    def heard(f0, f1):               # what the model hears (greedy), for checking weak ayahs
        ids_ = E[f0:f1].argmax(1); out_, prev = [], None
        for i in ids_:
            if i != prev and i != BLANK: out_.append(" " if i == SEP else inv[int(i)])
            prev = i
        return " ".join("".join(out_).split())
    hyp = {str(ui - off + 1): heard(first[ui], lastf[ui] + 1) for ui in range(off, len(units))
           if conf[ui - off] < -1.2 or chk[ui - off] > .25 or str(ui - off + 1) in rep}
    bas = [round(max(0, on[0] / FPS - .08), 2), round(min(segs[0][0], (of[0] + 1) / FPS + .15), 2)] if has_b else None
    out = {"u": url, "segs": segs, "w": wst, "b": bas, "e": rep, "conf": conf, "chk": chk, "hyp": hyp, "dur": round(dur, 2)}
    json.dump(out, open(os.path.join(OUT, f"{s}.json"), "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"{s}: done in {time.time() - t0:.0f}s, basmala={has_b}, conf mean {np.mean(conf):.2f} min {min(conf):.2f}, repeats in {len(rep)} ayahs", flush=True)


for s in SURAHS:
    try:
        run_surah(s)
    except Exception as e:
        import traceback; traceback.print_exc()
        print(s, "FAILED", e, flush=True)
