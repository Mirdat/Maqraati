"""Tafsirs that are read aloud from a book whose text is known: where every word of the text is in the sound.
  tafsir_audio.py plan <jobs> [ids]     the files of scripts/ta_src.json shared out over so many jobs, as JSON
  tafsir_audio.py hear <id:key,...>     letter probabilities and loudness of the files -> em/<id>_<key>.npz
  tafsir_audio.py dump <id:key,...>     the letters heard with their frames, and the pauses, small enough to take home -> hyp/<id>_<key>.json
  tafsir_audio.py place [id:key,...]    every word of the text that is read, on the sound -> pl/<id>_<key>.json (what is read is found by scripts/ta_book.py)"""
import glob, json, os, sys, time
mode, args, sys.argv = sys.argv[1], sys.argv[2:], ["tafsir_audio", "-"]
import numpy as np
SRC = json.load(open("scripts/ta_src.json")); SR, FPS = 16000, 50.0
def em_of(z): import torch; return torch.from_numpy(z["em8"].astype(np.float32) / 10 if "em8" in z.files else z["em"].astype(np.float32))      # the letters' probabilities, kept in tenths

if mode == "plan":
    n = int(args[0]); ids = args[1].split(",") if len(args) > 1 and args[1] else list(SRC); B = [[0, []] for _ in range(n)]
    def files(q): i, _, k = q.partition(":"); return [(i, x) for x in SRC[i] if not k or (x[0] != k[1:] if k[0] == "!" else x[0] == k)]      # a book, one of its files (saadi:002), or all but one (saadi:!002)
    for d, k in sorted(((x[2] + 60, f"{i}:{x[0]}") for q in ids for i, x in files(q)), reverse=True): b = min(B, key=lambda b: b[0]); b[0] += d; b[1].append(k)
    B = [b for b in B if b[1]]; print(json.dumps([",".join(b[1]) for b in B])); print([round(b[0] / 3600, 1) for b in B], file=sys.stderr)

if mode == "hear":
    sys.path.insert(0, "scripts"); from align2 import get, decode, emissions, rms_frames, mp3_index
    os.makedirs("em", exist_ok=True); bad = []; WIN = list(map(int, os.environ.get("WIN", "20,5").split(",")))
    if os.environ.get("ORT", "1") == "1":
        import align2
        try: align2.onnx()
        except Exception as ex: print("without onnx:", repr(ex)[:300], flush=True)
    for q in args[0].split(","):
        i, key = q.split(":"); row = next(x for x in SRC[i] if x[0] == key); url = row[1]
        if len(row) > 3:                          # a file whose parts do not belong together: [first byte, one after the last] of each piece that goes on without a break
            try: b = get(url)
            except Exception as ex: bad.append(q); print(q, "FAILED", repr(ex)[:300], flush=True); continue
            for j, (p0, p1) in enumerate(row[3]):
                try: x = decode(b[p0:p1]); em = emissions(x, *WIN); np.savez_compressed(f"em/{i}_{key}x{j}.npz", em8=np.clip(np.round(em.numpy() * 10), -127, 0).astype(np.int8), rms=rms_frames(x).astype(np.float32), info=json.dumps({"u": url, "at": [p0, p1], "dur": round(len(x) / SR, 2)})); print(q, j, round(len(x) / SR), "s", flush=True)
                except Exception as ex: print(q, j, "not read:", repr(ex)[:200], flush=True)
            continue
        try:
            t0 = time.time(); b = get(url); x = decode(b); offs, sr = mp3_index(b); sizes = np.diff(offs); n = len(offs); t1 = time.time()
            hdr = int.from_bytes(b[offs[0]:offs[0] + 4], "big"); v1 = hdr >> 19 & 3 == 3; spf = 1152; dur = n * spf / sr      # mp3_index doubles the rate of an MPEG-2 file
            kbps = ([0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320] if v1 else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160])[hdr >> 12 & 15]
            tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI", b"LAME") if t in b[max(0, offs[0] - 1500):offs[0] + 400]]
            k = kbps * 125 / ((offs[-1] - offs[0]) / ((n - 1) * spf / sr))            # Chrome counts bytes at the rate named in the first frame
            u, c = np.unique(sizes, return_counts=True); info = {"u": url, "sz": len(b), "frames": n, "sr": sr, "dur": round(dur, 2), "first": int(offs[0]), "sizes": [[int(p), int(r)] for p, r in sorted(zip(u, c), key=lambda v: -v[1])[:4]], "kinds": len(u), "kbps": kbps, "k": round(k, 6), "tag": tag}
            true = np.arange(n) * spf / sr; there = (np.array(offs) - offs[0]) / (kbps * 125); info["off"] = [round(float((there - true)[int(r * (n - 1))]), 2) for r in (.1, .25, .5, .75, 1)]
            em = emissions(x, *WIN); np.savez_compressed(f"em/{i}_{key}.npz", em8=np.clip(np.round(em.numpy() * 10), -127, 0).astype(np.int8), rms=rms_frames(x).astype(np.float32), info=json.dumps(info))
            print(q, info, "decoded", round(len(x) / SR, 2), f"{t1 - t0:.0f}s + {time.time() - t1:.0f}s", flush=True); del b, x, em
        except Exception as ex: bad.append(q); print(q, "FAILED", repr(ex)[:300], flush=True)
    if bad: raise SystemExit(f"failed: {bad}")

if mode == "dump":
    sys.path.insert(0, "scripts"); import torch
    from align2 import greedy
    os.makedirs("hyp", exist_ok=True)
    for f in sorted(glob.glob("em/*.npz")):
        z = np.load(f); em = em_of(z); rms = z["rms"]; T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]; hyp, hf = greedy(em); hf = np.array(hf)
        thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); q = np.concatenate([[False], rms < thr, [False]]); d = np.diff(q.astype(np.int8)); a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = b - a >= 6
        name = os.path.basename(f)[:-4]
        json.dump({"hyp": hyp, "hf": np.diff(np.concatenate([[0], hf])).tolist(), "qa": np.diff(np.concatenate([[0], a[k]])).tolist(), "qn": (b - a)[k].tolist(), "T": T, "info": json.loads(str(z["info"]))}, open(f"hyp/{name}.json", "w"), ensure_ascii=False, separators=(",", ":")); print(name, T, len(hyp), flush=True)

if mode == "place":                               # place [id:key,...]: every word of the text that is read, on the sound: em/*.npz -> pl/<id>_<key>.json
    sys.path.insert(0, "scripts"); import torch, torchaudio
    from align2 import greedy, vocab, BLANK
    from ta_book import Book, Index, FOLD, units, spoken, said, surahs, QPC
    LEAD = -.12; os.makedirs("pl", exist_ok=True); BK = {}; NAME = {"muyassar": "gharib"}; WHOLE = {"jalalayn", "siraj", "juzayy"}; IX = {}; only = set(args[0].split(",")) if args and args[0] else None
    def force3(em, f0, f1, wl):
        toks = [vocab[c] for w in wl for c in w]; own = [i for i, w in enumerate(wl) for _ in w]; f0, f1 = max(0, int(f0)), min(em.shape[0], int(f1))
        if not toks or f1 - f0 < len(toks) + sum(a == b for a, b in zip(toks, toks[1:])) + 2: return None
        ali, sc = torchaudio.functional.forced_align(em[f0:f1].unsqueeze(0), torch.tensor([toks], dtype=torch.int32), blank=BLANK); sp = torchaudio.functional.merge_tokens(ali[0], sc[0].exp(), blank=BLANK)
        st, en, q = [None] * len(wl), [None] * len(wl), [[] for _ in wl]
        for z, i in zip(sp, own):
            if st[i] is None: st[i] = f0 + z.start
            en[i] = f0 + z.end; q[i].append(float(z.score))
        return st, en, [float(np.mean(v)) if v else None for v in q]
    for f in sorted(glob.glob("em/*.npz")):
        name = os.path.basename(f)[:-4]; id, key = name.split("_")
        if only and f"{id}:{key}" not in only: continue
        t0 = time.time(); bid = NAME.get(id, id); z = np.load(f); em = em_of(z); rms = z["rms"]; info = json.loads(str(z["info"])); T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]
        hyp, hf = greedy(em); hf = np.array(hf); H = hyp.translate(FOLD); thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); d = np.diff(np.concatenate([[False], rms < thr, [False]]).astype(np.int8)); qa, qb = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = qb - qa >= 6; qa, qb = qa[k], qb[k]
        if bid in WHOLE or name == "muyassar_87":
            if bid not in BK: BK[bid] = Book(bid, surahs(bid))
            K = BK[bid]; e = K.extent(H)
        elif bid == "ashur":                         # too long to be held whole for every file
            if bid not in IX: IX[bid] = Index(bid)
            S = IX[bid].surahs(H); K = Book(bid, range(S[0], S[1] + 1)) if S else None; e = K and K.extent(H)
        else: K = Book(bid, [int(key)]); e = 0, len(K.B) - 1
        if not e: print(name, "reads nothing of the book's text", H[:80], flush=True); continue
        b0, b1 = e
        F = K.follow(H, b0, b1); U = units(F, hf, qa, qb); SP = {}
        def let(x):                                  # the letters as the speech model writes them, not folded
            if x[1] == "q": (s, a), i = x[2]; return said(QPC[s - 1][a - 1][i], s, a, i == 0)
            if x[0] not in SP: SP[x[0]] = spoken(K.B[x[0]])
            return SP[x[0]][x[2]]
        ST, EN, SC, bad = {}, {}, {}, 0
        for f0, f1, W in U:
            r = force3(em, f0, f1, [let(F.T[w]) for w in W])
            if r is None:                            # no room for the letters: where they were heard
                bad += 1
                for w in W:
                    if F.ok[w]: ST[w], EN[w], SC[w] = int(hf[F.lo[w]]), int(hf[F.hi[w]]) + 2, 0
                continue
            for w, a, b, q in zip(W, *r):
                if a is not None: ST[w], EN[w], SC[w] = a, b, q
        # what is recited in between, piece by piece, where it stands: [block, before which word of its text, ayah, first word, last word, how many of them are heard, (its surah, when that is the one before the block's)]
        P = []; nx = {}; pid = {}; NX = [0] * len(F.T)
        for w in range(len(F.T) - 1, -1, -1): b, k_, x = F.T[w]; nx[b] = x if k_ == "t" else nx.get(b, -1); NX[w] = nx[b]
        for w, (b, k_, x) in enumerate(F.T):
            if k_ != "q": continue
            a, i = x[0][1], x[1]; h = int(w in ST)
            if P and P[-1][:3] == [b - b0, NX[w], a] and P[-1][7] == x[0][0] and P[-1][4] == i - 1 and P[-1][6] == w - 1: P[-1][4] = i; P[-1][5] += h; P[-1][6] = w
            else: P.append([b - b0, NX[w], a, i, i, h, w, x[0][0]])
            pid[w] = len(P) - 1
        R = []; last = None                          # runs of words that follow each other: [block, the piece or -1 for the text, first word, start of the first, [steps to the next ones], end of the last], in 1/100 s
        for w in sorted(ST):
            b, k_, x = F.T[w]; p, i = (pid[w], x[1]) if k_ == "q" else (-1, x); t, e = max(0, round((ST[w] / FPS + LEAD) * 100)), round((EN[w] / FPS + LEAD) * 100 + 8)
            if last and last[:3] == (b, p, i - 1) and t - last[3] < 150: t = max(t, last[4]); R[-1][4].append(t - last[4]); R[-1][5] = max(e, t)
            else: t = max(t, last[4]) if last else t; R.append([b - b0, p, i, t, [], max(e, t)])
            last = (b, p, i, e, t)
        v = [x for x in SC.values() if x is not None]; left = F.left(12); ph = [round(hf[a] / FPS, 1) for a, _, _ in left]
        json.dump({"id": bid, "key": key, "from": K.key[b0], "to": K.key[b1], "runs": R, "ins": [p[:6] + ([p[7]] if p[7] != K.B[b0 + p[0]]["s"] else []) for p in P], "words": len(F.T), "dur": round(T / FPS, 2), "info": info}, open(f"pl/{name}.json", "w"), ensure_ascii=False, separators=(",", ":"))
        nt = sum(x[1] == "t" for x in F.T); print(f"{name}: {K.key[b0]}-{K.key[b1]}, words {len(F.T)} ({len(F.T) - nt} recited in between, {F.again} said again), placed {len(ST)}, sure {np.mean(v):.3f}, unsure {100 * np.mean(np.array(v) < .1):.2f} %, pieces {len(U)} ({bad} without room), said nowhere {len(left)} {ph[:12]}, runs {len(R)} ({time.time() - t0:.0f}s)", flush=True)
