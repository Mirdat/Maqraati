"""Al-Mukhtasar in English, read aloud (Dar Al-Mukhtasar's own podcast, one episode per surah): every ayah is recited in Arabic, then
explained in English. This finds where each ayah's recitation starts, so the app can play it ayah by ayah, and its word times.
  mukhtasar.py hear <surahs>      listen: letter probabilities of the Arabic model, loudness, and the English words (em/<s>.npz, en/<s>.json)
  mukhtasar.py place <tag> <surahs>   find the ayahs in what was heard -> data/parts/mukhtasar__<tag>.json, with a report
  mukhtasar.py merge              the parts -> data/mukhtasar_en.json"""
import ctypes, glob, json, os, re, subprocess, sys, time, urllib.request, urllib.parse
mode, args, sys.argv = sys.argv[1], sys.argv[2:], ["mukhtasar", "-"]
import numpy as np
FEED = "https://anchor.fm/s/10a3af13c/podcast/rss"; SR, FPS = 16000, 50.0

def episodes():
    t = urllib.request.urlopen(urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read().decode("utf-8", "replace"); E = {}
    for q in re.findall(r"<item>(.*?)</item>", t, re.S):
        n = re.search(r"\((\d+)\)", re.search(r"<title>(.*?)</title>", q, re.S)[1]); u = re.search(r'<enclosure[^>]*url="([^"]+)"', q)
        if n and u: E[int(n[1])] = u[1].replace("&amp;", "&")
    return E

def mp3_frames(b):
    """a constant 192 kbps file: where the first frame is, how many there are, and whether they are all alike"""
    p = 10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | (b[9] & 127)) if b[:3] == b"ID3" else 0
    from align2 import mp3_index
    offs, sr = mp3_index(b); d = np.diff(offs); return offs, sr, sorted(set(d.tolist()))

if mode == "hear":
    sys.path.insert(0, "scripts"); from align2 import get, decode, emissions, rms_frames
    from faster_whisper import WhisperModel
    wm = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=os.cpu_count()); E = episodes(); os.makedirs("em", exist_ok=True); os.makedirs("en", exist_ok=True)
    bad = []
    for s in map(int, args[0].split(",")):
        try:
            t0 = time.time(); b = get(E[s]); x = decode(b); offs, sr, sizes = mp3_frames(b); t1 = time.time(); n = len(offs); dur = n * 1152 / sr
            tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI", b"LAME") if t in b[max(0, offs[0] - 1500):offs[0] + 400]]; hdr = int.from_bytes(b[offs[0]:offs[0] + 4], "big")
            kbps = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320][hdr >> 12 & 15]
            # Chrome turns a time into a place in the file with the bit rate in the header; these frames are a little smaller than that, so it lands late
            k = kbps * 125 / ((offs[-1] - offs[0]) / ((n - 1) * 1152 / sr))
            info = {"u": E[s], "sz": len(b), "frames": n, "sr": sr, "dur": round(dur, 2), "first": int(offs[0]), "sizes": sizes[:6], "kbps": kbps, "k": round(k, 6), "tag": tag}
            print(s, info, "decoded", round(len(x) / SR, 2), flush=True)
            em = emissions(x); t2 = time.time(); np.savez(f"em/{s}.npz", em=em.numpy().astype(np.float16), rms=rms_frames(x).astype(np.float32), info=json.dumps(info)); del em
            W = []
            for c in range(0, len(x), 1200 * SR):
                if len(x) - c < SR: break
                segs, _ = wm.transcribe(x[c:c + 1200 * SR], language="en", condition_on_previous_text=False, word_timestamps=True, vad_filter=False, beam_size=1)
                W += [[round(c / SR + w.start, 2), round(c / SR + w.end, 2), w.word.strip(), round(w.probability, 2)] for g in segs for w in g.words]
            json.dump(W, open(f"en/{s}.json", "w"), ensure_ascii=False); print(f"   {len(x) / SR / 60:.1f} min of sound: download {t1 - t0:.0f}s, Arabic {t2 - t1:.0f}s, English {time.time() - t2:.0f}s, {len(W)} words", flush=True)
        except Exception as ex: bad.append(s); print(s, "FAILED", repr(ex)[:300], flush=True)
    if bad: raise SystemExit(f"failed: {bad}")

elif mode == "place":
    sys.path.insert(0, "scripts"); import torch
    from align2 import greedy, force, force2, refine_repeats, words, QPC, LEAD, BASMALA
    so = "/tmp/chain.so"; subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so, "scripts/chain.c"], check=True); lib = ctypes.CDLL(so)
    fp, ip = np.ctypeslib.ndpointer(np.float32), np.ctypeslib.ndpointer(np.int32)
    lib.chain.argtypes = [ip, ctypes.c_int, ip, ip, ctypes.c_int, fp, fp, ctypes.c_int, ip, ip, ctypes.POINTER(ctypes.c_float)]
    import edlib
    def quiet_runs(rms):
        """for every frame: how long the quiet has lasted when it starts, and when quiet starts after it (frames)"""
        thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); q = rms < thr; n = len(q); runs = []; i = 0
        while i < n:
            if q[i]:
                j = i
                while j < n and q[j]: j += 1
                if j - i >= 8: runs.append((i, j))
                i = j
            else: i += 1
        return runs, thr
    WORD = re.compile(r"[a-z']+"); STOP = set("the of and to a in is that he his him they them their it for with as on who will you be your are not have has which was from this i my me or by said say o an all those were do did if when than we our us but no so what there these at any had then".split())
    def bag(t): return [w for w in WORD.findall(t.lower().replace("’", "'")) if w not in STOP and len(w) > 2]
    out = {}; tag = args[0]; os.makedirs("data/parts", exist_ok=True)
    for s in map(int, args[1].split(",")):
        t0 = time.time(); z = np.load(f"em/{s}.npz"); em = torch.from_numpy(z["em"].astype(np.float32)); rms = z["rms"]; info = json.loads(str(z["info"])); T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]
        N = len(QPC[s - 1]); W = [words(s, a) for a in range(1, N + 1)]; ref = "".join(w for wl in W for w in wl); off = np.cumsum([0] + [sum(map(len, wl)) for wl in W]).astype(np.int32)
        pre = [] if s in (1, 9) else ["".join(BASMALA)]; ref0 = "".join(pre); off0 = np.concatenate([[0] * len(pre), off + len(ref0)]).astype(np.int32); K = len(pre)
        hyp, hf = greedy(em); hf = np.array(hf); al = {c: k for k, c in enumerate(sorted(set(ref0) | set(ref) | set(hyp)))}; runs, thr = quiet_runs(rms)
        rs, re_ = np.array([a for a, _ in runs]), np.array([b for _, b in runs])
        sb = np.zeros(len(hyp), np.float32); eb = np.zeros(len(hyp), np.float32)
        for j, f in enumerate(hf):                                   # a pause of 0.35 s or more just before / after this letter
            k = np.searchsorted(re_, f + 6) - 1
            if k >= 0 and re_[k] - rs[k] >= 17 and (j == 0 or hf[j - 1] <= rs[k] + 6): sb[j] = 4
            k = np.searchsorted(rs, f - 6)
            if k < len(rs) and re_[k] - rs[k] >= 17 and (j == len(hf) - 1 or hf[j + 1] >= re_[k] - 6): eb[j] = 4
        EN = json.load(open(f"en/{s}.json")); et = np.array([(p[0] + p[1]) / 2 for p in EN]); es, ee = np.array([p[0] for p in EN]), np.array([p[1] for p in EN])
        def english(f0, f1):
            """frames of the first and the last English word between two frames, when an explanation is read there; else None"""
            i = np.nonzero((es > f0 / FPS + .1) & (ee < f1 / FPS + .3))[0]; dense = [v for v in i if ((es >= es[v] - .01) & (es < es[v] + 4)).sum() >= 6]
            if len(dense) < 8: return None
            back = [v for v in i if ((ee <= ee[v] + .01) & (ee > ee[v] - 4)).sum() >= 6]; k = dense[0]
            while k > 0 and es[k] - ee[k - 1] < 1 and es[k] - es[k - 1] < 2.5: k -= 1                     # the words just before belong to it too
            return int(es[k] * FPS), int(ee[back[-1]] * FPS)
        jmin = int(np.searchsorted(hf, 14 * FPS)); os_, oe_ = np.zeros(N + K, np.int32), np.zeros(N + K, np.int32); sc = ctypes.c_float()
        bad = lib.chain(np.array([al[c] for c in hyp], np.int32), len(hyp), np.array([al[c] for c in ref0 + ref], np.int32), off0, N + K, sb, eb, jmin, os_, oe_, ctypes.byref(sc))
        if bad: print(s, "NO CHAIN at", bad); continue
        bs = [round(float(hf[os_[0]]) / FPS, 1), round(float(hf[oe_[0]]) / FPS, 1), round(1 - edlib.align(ref0, hyp[os_[0]:oe_[0] + 1], task="distance")["editDistance"] / len(ref0), 2)] if K else None; os_, oe_ = os_[K:], oe_[K:]
        # the reader may begin an ayah, stop and go back; the explanation may be read between two parts of it; or a phrase of it is said again inside the explanation:
        # look for an earlier beginning after the ayah before, and for a last part before the ayah after
        two = {}; os0, oe0 = os_.copy(), oe_.copy(); j00 = int(np.searchsorted(hf, bs[1] * FPS)) + 1 if K else jmin
        def find(X, H):
            """X a list of texts, the longest that is heard in H -> (letters, wrong, first, last)"""
            best = None
            for y in X:
                n = len(y); z_ = edlib.align(y, H, mode="HW", task="locations"); d = z_["editDistance"]
                if d <= (.2 if n < 20 else .3) * n and (best is None or n - 2 * d > best[0] - 2 * best[1]): best = (n, d, *z_["locations"][0])
            return best
        for a in range(N):
            tx_ = ref[off[a]:off[a + 1]]; j0 = oe_[a - 1] + 1 if a else j00; n_ = len(tx_); H = hyp[j0:os_[a]]
            m_ = find([tx_[:v] for v in (15, 20, 28, 40, 60, 90, 130) if v < n_] + ([tx_] if n_ >= 8 else []), H) if len(H) > 6 else None
            if m_:
                e0, e1 = int(j0 + m_[2]), int(j0 + m_[3]); whole = m_[0] >= .9 * n_; eng_ = english(hf[e1], hf[os_[a]])
                print(f"   earlier beginning {s}:{a + 1}: {hf[os_[a]] / FPS:.1f} -> {hf[e0] / FPS:.1f} ({m_[0]} letters, {m_[1]} wrong{', the whole ayah' if whole else ''}{', then an explanation' if eng_ else ''}) heard {hyp[e0:e1 + 1]}")
                if whole and eng_: oe_[a] = e1
                elif eng_: two[a] = eng_
                os_[a] = e0
            j1 = os_[a + 1] if a + 1 < N else len(hyp); H = hyp[oe_[a] + 1:j1]
            m_ = find([tx_[-v:] for v in (15, 20, 28, 40, 60, 90, 130) if v < n_], H) if len(H) > 14 and a not in two and not (m_ and whole and eng_) else None
            if m_:
                e0, e1 = int(oe_[a] + 1 + m_[2]), int(oe_[a] + 1 + m_[3]); eng_ = english(hf[oe_[a]], hf[e0])
                print(f"   a last part after it {s}:{a + 1}: ended {hf[oe_[a]] / FPS:.1f}, heard again {hf[e0] / FPS:.1f}-{hf[e1] / FPS:.1f} ({m_[0]} letters, {m_[1]} wrong{', after an explanation' if eng_ else ''}) {hyp[e0:e1 + 1]}")
                if eng_: two[a] = eng_
                oe_[a] = e1
        segs, w, r, x_, q, rec, held = [], [], [], [], [], [], []
        soft = np.convolve(rms, np.ones(5) / 5, "same"); near0, near1 = [], []
        def quietest(u, v): u, v = u + 2, max(u + 4, v); return u + int(soft[u:v].argmin())
        def between(u, v): return int(np.searchsorted(hf, v) - np.searchsorted(hf, u))       # letters heard from frame u till frame v
        def voice0(f0, a=0):
            """the voice starts where the pause before a letter ends; when English runs into it without a pause, at the quietest place before it"""
            k = np.searchsorted(re_, f0 + 8) - 1; p = int(re_[k]) if k >= 0 else 0; i = int(np.searchsorted(hf, f0)); n = between(p, f0)
            if f0 - p < 60 and n < 4 or f0 - p < 150 and n < 2: return max(0, p - 8)
            if f0 - p >= 60 and i and f0 - hf[i - 1] > 150: return max(0, f0 - 18)
            g = quietest(int(hf[i - 1]), f0) if i else f0 - 10
            if a: near0.append((a, round(g / FPS, 2), round((f0 - g) / FPS, 1), hyp[max(0, i - 8):i] + "|" + hyp[i:i + 6]))
            return max(0, g)
        def voice1(f1, a=0, tail=""):
            """... and stops where the next pause starts; the last syllable may be held long: then no other letters are heard in it, and no English"""
            k = np.searchsorted(rs, f1 - 3); p = int(rs[k]) if k < len(rs) else T; n = between(f1 + 5, p); g1 = f1 + 25; j = int(np.searchsorted(hf, f1 + 1))
            sure = tail and edlib.align(tail[-5:], hyp[max(0, j - 6):j], mode="HW")["editDistance"] <= 1             # the end of the ayah was heard well: what follows is something else
            if p - f1 < 100 and (n < 2 or not sure): g1 = p
            elif p - f1 < 300 and n < 2 and ((es > f1 / FPS + .3) & (es < p / FPS - .2)).sum() < 2:
                g1 = p
                if a: held.append((a, round((p - f1) / FPS, 1)))
            elif n:
                fl = int(hf[np.searchsorted(hf, f1 + 5)])
                if fl - f1 < 250:
                    g1 = quietest(f1, fl)
                    if a: near1.append((a, round(g1 / FPS, 2), round((g1 - f1) / FPS, 1), hyp[max(0, j - 6):j] + "|" + hyp[j:j + 8]))
                    return int(min(T, g1 + 2))
            return int(min(T, g1 + 6))
        def heard(X, i0, i1):
            """X: [(key, text)]; the one that is heard best among the letters i0..i1 -> key, frames of its first and last letter, letters, wrong"""
            best = None
            for k, y in X:
                z_ = edlib.align(y, hyp[i0:i1], mode="HW", task="locations"); d = z_["editDistance"]; v = len(y) - 2.5 * d
                if best is None or v > best[0]: best = (v, k, int(hf[i0 + z_["locations"][0][0]]), int(hf[i0 + z_["locations"][0][1]]), len(y), d)
            return best[1:]
        for a in range(N):
            h = hyp[os_[a]:oe_[a] + 1]; t = ref[off[a]:off[a + 1]]; q.append(1 - edlib.align(t, h, task="distance")["editDistance"] / max(len(t), len(h), 1))
            f0, f1 = int(hf[os_[a]]), int(hf[oe_[a]])
            g0, g1 = voice0(f0, a + 1), voice1(f1, a + 1, t)
            rec.append((g0, g1))
        for a in range(N):
            g0, g1 = rec[a]; g1 = min(g1, rec[a + 1][0] + 4) if a + 1 < N else g1; wl = W[a]; one = force2(em, g0, g1, wl)
            if one is None: w.append(None); r.append(None); x_.append(round(g1 / FPS, 2)); continue
            st = one[0]; ev = None
            if a in two:                                              # each part takes the words that are heard in it
                i0, i1, i2 = (int(np.searchsorted(hf, v)) for v in (g0, two[a][0] + 25, g1)); n = len(wl)
                m, _, e1, l1, d1 = heard([(v, "".join(wl[:v])) for v in range(1, n + 1)], i0, max(i1, i0 + 3)); k0, b2, _, l2, d2 = heard([(v, "".join(wl[v:])) for v in range(n)], max(i1, i0 + 3), i2)
                if k0 > m:                                            # words in between that were heard badly: where they fit best
                    c = [(heard([(0, "".join(wl[:v]))], i0, max(i1, i0 + 3)), heard([(0, "".join(wl[v:]))], max(i1, i0 + 3), i2), v) for v in range(m, k0 + 1)]
                    (_, _, e1, l1, d1), (_, b2, _, l2, d2), m = min(c, key=lambda v: v[0][4] + v[1][4]); k0 = m
                p1, p2 = min(voice1(e1, 0, "".join(wl[:m])), two[a][0] + 25), voice0(b2); A1, A2 = force2(em, g0, p1, wl[:m]), force2(em, p2, g1, wl[k0:])
                if A1 and A2 and k0 <= m:
                    ev = [[round(max(g0 / FPS, f / FPS + LEAD), 2), k] for k, f in enumerate(A1[0])] + [[round(p1 / FPS, 2), -1]] + [[round(f / FPS + LEAD, 2), k0 + k] for k, f in enumerate(A2[0])]
                print(f"   {s}:{a + 1} {'read in two parts' if ev else 'NOT TAKEN as read in two parts'}: words 1-{m} from {g0 / FPS:.1f} ({l1} letters, {d1} wrong), explanation {p1 / FPS:.1f}-{p2 / FPS:.1f}, words {k0 + 1}-{n} till {g1 / FPS:.1f} ({l2}, {d2})")
            rep = refine_repeats(em, rms, thr, wl, g0, g1) if not ev else None
            if rep:
                again = force2(em, g0, g1, [wl[k] for _, k in rep[0]])
                if again and again[2] - 10 > one[2]: ev = [[round(max(g0 / FPS, f / FPS + LEAD), 2), k] for f, (_, k) in zip(again[0], rep[0])]
            starts = [round(max(g0 / FPS, f / FPS + LEAD), 2) for f in st]
            if ev:
                seen = {}
                for t_, k in ev: seen.setdefault(k, t_)
                starts = [seen[k] for k in range(len(wl))]
            w.append(starts); r.append(ev); x_.append(round(g1 / FPS, 2))
        last = max((b for b in (np.nonzero(rms > thr)[0][-1:] + 25)), default=T); end = min(info["dur"], last / FPS)
        for a in range(N): segs.append([round(rec[a][0] / FPS, 2), round(rec[a + 1][0] / FPS if a + 1 < N else end, 2)])
        # the English after each recitation must be about that ayah: compared with the book's text (another edition, so only roughly alike)
        rep_, off_ = {}, None
        try:
            tx = json.load(urllib.request.urlopen(f"https://raw.githubusercontent.com/spa5k/tafsir_api/main/tafsir/en-tafsir-al-mukhtasar/{s}.json", timeout=60)); tx = {v["ayah"]: v["text"] for v in tx.get("ayahs", tx) if v} if isinstance(tx, dict) else {v["ayah"]: v["text"] for v in tx}
            B = [bag(tx.get(a + 1, "")) for a in range(N)]; df = {}
            for b in B:
                for v in set(b): df[v] = df.get(v, 0) + 1
            V = {v: k for k, v in enumerate(df)}; idf = np.array([np.log(1 + N / df[v]) for v in V]) if V else np.zeros(0)
            def vec(b):
                v = np.zeros(len(V))
                for c in b:
                    if c in V: v[V[c]] += 1
                v = np.sqrt(v) * idf; n = np.linalg.norm(v); return v / n if n else v
            R = np.array([vec(b) for b in B]); said = []
            for a in range(N):
                i0, i1 = np.searchsorted(et, x_[a]), np.searchsorted(et, segs[a][1]); said.append(" ".join(p[2] for p in EN[i0:i1]))
            Hh = np.array([vec(bag(t)) for t in said]); C = Hh @ R.T; off_ = C
        except Exception as ex: print("   no text check:", repr(ex)[:200])
        eng = [round(segs[a][1] - x_[a], 1) for a in range(N)]
        low = [(a + 1, round(q[a], 2)) for a in range(N) if q[a] < .7]; short = [a + 1 for a in range(N) if eng[a] < 2.0]; miss = []
        if off_ is not None:
            for a in range(N):
                lo, hi = max(0, a - 3), min(N, a + 4); b = lo + int(off_[a, lo:hi].argmax())
                if b != a and off_[a, b] > off_[a, a] + .12: miss.append((a + 1, b + 1, round(float(off_[a, a]), 2), round(float(off_[a, b]), 2)))
        rr = [len(W[a]) and (x_[a] - segs[a][0]) / max(1, off[a + 1] - off[a]) for a in range(N)]
        print(f"{s}: {N} ayahs, letters right p5/p50 {np.percentile(q, 5):.2f}/{np.percentile(q, 50):.2f}, basmala {bs}, first ayah at {float(segs[0][0])}, last {float(segs[-1][0])}-{float(segs[-1][1])} of {info['dur']}, repeats {sum(v is not None for v in r)}, own text likeness p50 {np.median([off_[a, a] for a in range(N)]) if off_ is not None else -1:.2f} ({time.time() - t0:.0f}s)")
        if held: print(f"   last syllable held long: {len(held)} ayahs, longest", sorted(held, key=lambda v: -v[1])[:4])
        if near0: print(f"   begins without a pause: {len(near0)} ayahs", near0[:60])
        if near1: print(f"   English follows without a pause: {len(near1)} ayahs", near1[:60])
        if low: print("   letters doubtful:", low[:60])
        if short: print("   recited with hardly any explanation after it:", short[:80])
        if miss: print("   explanation looks like another ayah's (ayah, looks like, own, other):", miss[:60])
        slow = [(a + 1, round(float(rr[a] / np.median(rr)), 1)) for a in range(N) if rr[a] > 2.2 * np.median(rr)]
        if slow: print("   recitation much longer than usual:", slow[:40])
        if off_ is not None:
            nb = np.array([len(WORD.findall(tx.get(a + 1, "").lower())) for a in range(N)]); e_ = np.array(eng); rate = float(np.median(e_[nb > 8] / nb[nb > 8])) if (nb > 8).any() else .33; ex_ = nb * rate
            print("   explanation much shorter than the book's (ayah, is, expected):", [(a + 1, float(e_[a]), round(float(ex_[a]), 1)) for a in range(N) if nb[a] >= 5 and e_[a] < .35 * ex_[a] and ex_[a] - e_[a] > 3][:40])
            print("   explanation much longer:", [(a + 1, float(e_[a]), round(float(ex_[a]), 1)) for a in range(N) if e_[a] > 2.1 * ex_[a] + 4][:40])
        for w_ in os.environ.get("WORDS", "").split(","):
            if w_.startswith(f"{s}:"):
                a_, b_ = map(float, w_.split(":")[1].split("-")); print("   words", w_, " ".join(f"{p[2]}@{p[0]:.1f}" for p in EN if a_ <= p[0] <= b_)); print("   pauses", w_, [(round(u / FPS, 1), round(v / FPS, 1)) for u, v in runs if a_ <= u / FPS <= b_ and v - u >= 12])
        if os.environ.get("SHOW"):
            for a in range(N): print(f"   {a + 1:3d} {segs[a][0]:8.2f} arabic to {x_[a]:8.2f} next {segs[a][1]:8.2f} q {q[a]:.2f} {'R' if r[a] else ' '} | {(said[a] if off_ is not None else '')[:int(os.environ['SHOW'])]}")
        segs = [[float(v) for v in g] for g in segs]; x_ = [float(v) for v in x_]
        out[str(s)] = {"u": info["u"], "k": info.get("k", 1), "segs": segs, "w": w, "r": r if any(r) else None, "x": x_, "dur": info["dur"], "frames": info["frames"], "sz": info["sz"], "q": [round(v, 2) for v in q]}
        sys.stdout.flush(); json.dump(out, open(f"data/parts/mukhtasar__{tag}.json", "w"), separators=(",", ":"))

elif mode == "merge":
    # after listening. st, x, w, en: where the ayah starts, where its recitation ends, its words, its end
    FIX = {(45, 1): dict(st=58.55, x=64.9, w=[58.65]),                       # ha mim, not the "in the name of Allah" before it
           (69, 2): dict(st=59.45, x=63.45, w=[59.55, 60.0]),                # ma l-haqqah, said right after the explanation of 69:1
           (7, 204): dict(en=9740.45, j=[9715.75, 9728.5]),                  # its explanation comes after the first part of 7:205,
           (7, 205): dict(j=[9728.4, 9740.55], x=9752.75),                   # ... which is then finished
           (38, 53): dict(en=1588.2), (38, 54): dict(en=1599.0, j=[1608.35, 1588.35]),   # the explanation of 38:54 is read before it
           (87, 2): dict(en=71.3, x=58.4, j=[58.45, 68.2]), (87, 3): dict(en=65.15, x=68.05, j=[68.1, 58.5]),      # these two were read in each other's place
           (79, 40): dict(st=450.05, w=[450.05, 451.08, 451.52, 452.22, 453.22, 454.38, 454.98, 456.92, 457.32]),      # it began inside the last words of the explanation before it
           (28, 30): dict(en_x=.35)}                                          # the episode has the explanation of 26:218 here by mistake: only the recitation is kept
    # in the episode of surah 43 each explanation from ayah 62 on comes after the recitation of the next ayah; at 85 two follow each other (the second starts at 2374.1)
    LATE = {43: (62, 85, 2374.1)}
    D = {}
    for f in glob.glob("parts/**/mukhtasar__*.json", recursive=True): D.update(json.load(open(f)))
    for e in D.values():
        e.pop("q", None)
        if not e.get("r"): e.pop("r", None)
    for (s, a), c in FIX.items():
        e = D[str(s)]; i = a - 1
        if "st" in c: e["segs"][i][0] = c["st"]; e["w"][i] = c["w"]
        if "st" in c and i: e["segs"][i - 1][1] = c["st"]
        if "x" in c: e["x"][i] = c["x"]
        if "en_x" in c: e["segs"][i][1] = round(e["x"][i] + c["en_x"], 2)
        if "en" in c: e["segs"][i][1] = c["en"]
        if "j" in c: e.setdefault("j", {})[str(a)] = c["j"]
        print("corrected", (s, a), e["segs"][i], "recited till", e["x"][i], "jump", e.get("j", {}).get(str(a)), "words", e["w"][i], (e.get("r") or {i: None})[i])
    for s, (a0, a1, cut) in LATE.items():
        e = D[str(s)]; S0 = [list(g) for g in e["segs"]]; J = e["j"] = {}
        for a in range(a0, a1 + 1):
            i = a - 1; frm, to = (e["x"][i + 1], S0[i + 1][1]) if a < a1 else (cut, S0[i][1])
            if a == a1 - 1: to = cut
            J[str(a)] = [round(e["x"][i] + .1, 2), round(frm, 2)]; e["segs"][i] = [S0[i][0], to]
        print("explanations put with their ayahs:", s, {k: (v, e["segs"][int(k) - 1]) for k, v in list(J.items())[:3] + list(J.items())[-3:]})
    D = {str(s): D[str(s)] for s in range(1, 115) if str(s) in D}; json.dump(D, open("data/mukhtasar_en.json", "w"), ensure_ascii=False, separators=(",", ":")); print(len(D), "surahs,", sum(len(e["segs"]) for e in D.values()), "ayahs, missing", [s for s in range(1, 115) if str(s) not in D])
