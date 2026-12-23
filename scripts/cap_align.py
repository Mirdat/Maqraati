"""When each word of the English explanations is said (forced alignment with an English letter model).
  cap_align.py align <tag> <surah,surah:a-b,...>   words from data/cap/mukhtasar_en/<s>.json -> cap/al_<tag>.json, with a report
  cap_align.py pack                                the parts -> data/cap/mukhtasar_en/<s>.json (times), and the end of a recitation in data/mukhtasar_en.json when the English begins before it"""
import glob, json, os, re, sys, time, urllib.request
import numpy as np
mode = sys.argv[1]; SR = 16000; CAP = os.environ.get("CAP") or "data/cap/mukhtasar_en/"
ONES = "ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN".split(); TENS = "x x TWENTY THIRTY FORTY FIFTY SIXTY SEVENTY EIGHTY NINETY".split()
def number(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (ONES[n % 10] if n % 10 else "")
    if n < 1000: return ONES[n // 100] + "HUNDRED" + (number(n % 100) if n % 100 else "")
    return number(n // 1000) + "THOUSAND" + (number(n % 1000) if n % 1000 else "")
def spoken(w):
    """the letters of a word as it is said"""
    w = w.replace("ﷺ", " SALLALLAHU ALAYHI WASALLAM ").replace("’", "'").replace("‘", "'"); w = re.sub(r"\d+", lambda m: number(int(m[0])), w); w = re.sub(r"\bi\.e\.", "IE", w)
    return re.sub(r"[^A-Z']", "", w.upper()).strip("'")
if mode == "align":
    import torch, torchaudio
    from torchaudio.functional import forced_align, merge_tokens
    B = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H; model = B.get_model().eval(); LAB = {c: i for i, c in enumerate(B.get_labels())}; BAR = LAB["|"]; torch.set_num_threads(os.cpu_count())
    D = json.load(open("data/mukhtasar_en.json")); WIN = json.load(open("scripts/cap_windows.json")); out = {}
    @torch.inference_mode()
    def emit(y):
        """letter probabilities, 50 a second; long explanations in pieces that overlap"""
        L, H, ov = [], 30 * SR, 2 * SR; n = len(y); i = 0
        while True:
            a, b = max(0, i - ov), min(n, i + H + ov); e = torch.log_softmax(model(torch.from_numpy(y[a:b].copy())[None])[0][0], -1); k0 = (i - a) // 320; k1 = k0 + (H // 320 if i + H < n else len(e)); L.append(e[k0:k1]); i += H
            if i >= n: return torch.cat(L)
    for spec in sys.argv[3].split(","):
        s = spec.split(":")[0]; f = f"{CAP}{s}.json"
        if not os.path.exists(f): print(s, "no words"); continue
        C = json.load(open(f)); e = D[s]; A0, A1 = map(int, spec.split(":")[1].split("-")) if ":" in spec else (1, len(e["segs"])); t0 = time.time()
        open("/tmp/a.mp3", "wb").write(urllib.request.urlopen(urllib.request.Request(e["u"], headers={"User-Agent": "Mozilla/5.0"}), timeout=600).read())
        import subprocess
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "/tmp/a.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32); out.setdefault(s, {}); low = []; bad = []
        for a in range(A0, A1 + 1):
            c = C["a"].get(str(a)); W = WIN[s][str(a)]
            if not c or not c[1] or not W: continue
            P = [(max(0, u - (.1 if i else .25)), v + .1) for i, (u, v) in enumerate(W)]
            # a first word ("Indeed,") may stand before the marked end of the recitation: look from the last word of the ayah on
            i = a - 1; r = (e.get("r") or [None] * len(e["segs"]))[i]; last = max(z for z, k in r if k >= 0) if r else e["w"][i][-1]; xx = e["x"][i]
            for n_, (u, v) in enumerate(P):
                if abs(W[n_][0] - xx) < 3.6 and last < xx: P[n_] = (max(last + .4, min(u, xx - 2.6)), v)
            y = np.concatenate([x[int(u * SR):int(v * SR)] for u, v in P]); tok, own = [], []
            for i, k in enumerate(c[1]):
                t = spoken(C["w"][k])
                if not t: continue
                if tok: tok.append(BAR); own.append(-1)
                tok += [LAB[q] for q in t]; own += [i] * len(t)
            if len(y) < 1600 or not tok: continue
            y = (y - y.mean()) / (y.std() + 1e-6); em = emit(y.astype(np.float32))
            if len(em) < len(tok) + 4: bad.append((a, "too short", len(em), len(tok))); continue
            al, sc = forced_align(em[None], torch.tensor([tok], dtype=torch.int32), blank=0); sp = merge_tokens(al[0], sc[0].exp()); st, en, q = {}, {}, {}
            for o, z in zip(own, sp):
                if o < 0: continue
                st.setdefault(o, z.start); en[o] = z.end; q.setdefault(o, []).append(float(z.score))
            def when(fr):
                t = fr * .02
                for u, v in P:
                    if t <= v - u + 1e-6: return u + t
                    t -= v - u
                return P[-1][1]
            T, E_, S_ = [], [], []
            for i in range(len(c[1])):
                T.append(round(when(st[i]), 2) if i in st else None); E_.append(round(when(en[i]), 2) if i in en else None); S_.append(round(float(np.mean(q[i])), 2) if i in q else None)
            for i in range(len(T) - 1, -1, -1):
                if T[i] is None: T[i] = T[i + 1] if i + 1 < len(T) and T[i + 1] is not None else (T[i - 1] if i and T[i - 1] is not None else round(P[0][0], 2)); E_[i] = T[i]; S_[i] = 1
            out[s][str(a)] = [T, E_, S_]; m = float(np.mean(S_)); weak = [i for i, v in enumerate(S_) if v < .12]
            if os.environ.get("CAP") == "cap_draft/":
                odd = [i for i, v in enumerate(S_) if v < .1 and len(spoken(C["w"][c[1][i]])) > 3]
                if odd: print(f"ODD {s}:{a}", " / ".join(" ".join(C["w"][k] for k in c[1][max(0, i - 2):i]) + f" [{C['w'][c[1][i]]} {S_[i]:.2f}] " + " ".join(C["w"][k] for k in c[1][i + 1:i + 2]) for i in odd))
            if m < .55 or len(weak) > max(2, .12 * len(S_)): low.append((a, round(m, 2), len(weak), len(S_), " ".join(C["w"][c[1][i]] for i in weak[:8])))
        n = sum(len(v[0]) for v in out[s].values()); allq = [v for q_ in out[s].values() for v in q_[2]]
        print(f"{spec}: {len(out[s])} ayahs, {n} words, sure {np.mean(allq):.2f}, unsure words {100 * np.mean(np.array(allq) < .12):.1f} %, {time.time() - t0:.0f}s"); print("   weak:", low[:40]); print("   left out:", bad, flush=True)
    os.makedirs("cap", exist_ok=True); json.dump(out, open(f"cap/al_{sys.argv[2]}.json", "w"), separators=(",", ":"))
else:
    R = {}
    for f in glob.glob("parts/**/al_*.json", recursive=True):
        for s, v in json.load(open(f)).items(): R.setdefault(s, {}).update(v)
    D = json.load(open("data/mukhtasar_en.json")); moved = 0; n = 0; skipped = 0
    for s, v in R.items():
        C = json.load(open(f"{CAP}{s}.json"))
        for a, (T, E_, S_) in v.items():
            c = C["a"][a]
            # words on the screen that are not read in the recording (three or more in a row that were not heard) are not lit
            i = 0
            while i < len(T):
                j = i
                while j < len(T) and S_[j] < .12: j += 1
                if j - i >= 3:
                    for q in range(i, j): T[q] = T[j] if j < len(T) else round(E_[i - 1] + 60, 2) if i else T[q]
                    skipped += 1
                i = max(j, i + 1)
            for i in range(1, len(T)): T[i] = max(T[i], T[i - 1])
            c[0] = T[0]; c[2] = [0] + [round((q - p) * 100) for p, q in zip(T, T[1:])]; n += 1
            # the recitation is over when the English begins
            i = int(a) - 1; e = D[s]; good = next((k for k in range(min(4, len(S_))) if S_[k] > .3), None); j = (e.get("j") or {}).get(a); r = (e.get("r") or [None] * len(e["segs"]))[i]; last = max(t for t, k in r if k >= 0) if r else e["w"][i][-1]
            if good == 0 and not j and not (r and any(k < 0 for _, k in r)) and last + .3 < T[0] < e["x"][i] - .05: e["x"][i] = round(T[0] - .04, 2); moved += 1
        json.dump(C, open(f"{CAP}{s}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(D, open("data/mukhtasar_en.json", "w"), ensure_ascii=False, separators=(",", ":")); print(len(R), "surahs,", n, "ayahs timed; recitations that end earlier than marked:", moved, "; places on the screen that are not read:", skipped)
