"""Al-Mukhtasar in Arabic, 7th edition, read aloud (Dar Al-Mukhtasar's own podcast, one episode per surah): the surah's name and aim, then every
ayah (or a few together) is recited and its explanation read. The words of both are known, so both are laid on the sound together.
  mukhtasar_ar.py hear <surahs>          letter probabilities and loudness of the episodes -> em/<s>.npz
  mukhtasar_ar.py place <tag> <surahs>   where each ayah, each explanation and each word is -> data/parts/mukhtasar_ar__<tag>.json, with a report
  mukhtasar_ar.py merge                  the parts -> data/mukhtasar_ar.json, data/cap/mukhtasar_ar/"""
import glob, json, os, re, sys, time, urllib.request
mode, args, sys.argv = sys.argv[1], sys.argv[2:], ["mukhtasar_ar", "-"]
import numpy as np
FEED = "https://anchor.fm/s/fbad4c00/podcast/rss"; SR, FPS = 16000, 50.0

def episodes():
    t = urllib.request.urlopen(urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read().decode("utf-8", "replace"); E = {}
    for q in re.findall(r"<item>(.*?)</item>", t, re.S):
        n = re.search(r"\b(\d{3})\b", re.search(r"<title>(.*?)</title>", q, re.S)[1]); u = re.search(r'<enclosure[^>]*url="([^"]+)"', q)
        if n and u: E[int(n[1])] = u[1].replace("&amp;", "&")
    return E

if mode == "hear":
    sys.path.insert(0, "scripts"); from align2 import get, decode, emissions, rms_frames, mp3_index
    E = episodes(); os.makedirs("em", exist_ok=True); bad = []
    for s in map(int, args[0].split(",")):
        try:
            t0 = time.time(); b = get(E[s]); x = decode(b); offs, sr = mp3_index(b); sizes = np.diff(offs); n = len(offs); t1 = time.time()
            hdr = int.from_bytes(b[offs[0]:offs[0] + 4], "big"); v1 = hdr >> 19 & 3 == 3; spf = 1152 if v1 else 576; dur = n * spf / sr
            kbps = ([0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320] if v1 else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160])[hdr >> 12 & 15]
            tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI", b"LAME") if t in b[max(0, offs[0] - 1500):offs[0] + 400]]
            k = kbps * 125 / ((offs[-1] - offs[0]) / ((n - 1) * spf / sr))            # Chrome counts bytes at the rate named in the first frame
            u, c = np.unique(sizes, return_counts=True); info = {"u": E[s], "sz": len(b), "frames": n, "sr": sr, "dur": round(dur, 2), "first": int(offs[0]), "sizes": [[int(p), int(q)] for p, q in sorted(zip(u, c), key=lambda v: -v[1])[:4]], "kbps": kbps, "k": round(k, 6), "tag": tag}
            # how far a place counted that way is from the true one, over the file
            true = np.arange(n) * spf / sr; there = (np.array(offs) - offs[0]) / (kbps * 125); info["off"] = [round(float((there - true)[int(q * (n - 1))]), 2) for q in (.1, .25, .5, .75, 1)]
            em = emissions(x); os.makedirs("em", exist_ok=True); np.savez(f"em/{s}.npz", em=np.maximum(em.numpy(), -30).round(2).astype(np.float16), rms=rms_frames(x).astype(np.float32), info=json.dumps(info))
            print(s, info, "decoded", round(len(x) / SR, 2), f"{t1 - t0:.0f}s + {time.time() - t1:.0f}s", flush=True)
        except Exception as ex: bad.append(s); print(s, "FAILED", repr(ex)[:300], flush=True)
    if bad: raise SystemExit(f"failed: {bad}")

# ---------------------------------------------------------------- the text
NAMES = {"الم": "الف لام ميم", "المص": "الف لام ميم صاد", "الر": "الف لام را", "المر": "الف لام ميم را", "كهيعص": "كاف ها يا عين صاد", "طه": "طا ها", "طسم": "طا سين ميم", "طس": "طا سين",
         "يس": "يا سين", "ص": "صاد", "حم": "حا ميم", "عسق": "عين سين قاف", "ق": "قاف", "ن": "نون"}
OPEN = {2, 3, 7, 10, 11, 12, 13, 14, 15, 19, 20, 26, 27, 28, 29, 30, 31, 32, 36, 38, 40, 41, 42, 43, 44, 45, 46, 50, 68}
LET = re.compile(r"[\u0621-\u064A\u0671\u0670]")
def tokens(t):
    """the words as they are shown; a dash or another sign that stands alone goes with the word it belongs to"""
    t = t.replace("_", "").replace("\u200f", "").replace("\u200e", ""); W = []; pend = ""; dash = num = False
    for w in t.split():
        if re.fullmatch(r"[\d\u0660-\u0669\u06F0-\u06F9]+[.)]?", w): pend = (pend + " " + w).strip(); num = True; continue      # a number of a list, not read
        if num and re.fullmatch(r"[-–—.]", w): pend += " " + w; num = False; continue
        num = False
        if LET.search(w) or "ﷺ" in w or "ﷻ" in w: W.append((pend + " " + w).strip()); pend = ""
        elif re.fullmatch(r"[-–—]", w) and not dash: pend = (pend + " " + w).strip(); dash = True; continue       # an opening dash
        elif W and not pend: W[-1] += " " + w
        else: pend = (pend + " " + w).strip()
        if re.search(r"[-–—][:،؛.)]*$", w) and dash and not re.match(r"[-–—].+", w): dash = False
    if pend and W: W[-1] += " " + pend
    return W

if mode in ("place", "text"):
    N = [len(s) for s in json.load(open("data/qpc_words.json"))]
    def load_text():
        T = {}
        for f in glob.glob("txt/*.json"): T.update(json.load(open(f)))
        i = 0; B = {}
        for s in range(1, 115):
            for a in range(1, N[s - 1] + 1):
                i += 1; r = T.get(str(i)); B[(s, a)] = " ".join(r["x"]) if r else ""
        return B

def base_text(s):
    """the older edition's text that the app already shows in its Tafsir tab (an open text file at jsDelivr)"""
    for k in range(4):
        try: j = json.load(urllib.request.urlopen(urllib.request.Request(f"https://cdn.jsdelivr.net/gh/spa5k/tafsir_api@311a038bf532fa84566ca1bb2cdbeb210da3d5ed/tafsir/ar-tafsir-al-mukhtasar/{s}.json", headers={"User-Agent": "Mozilla/5.0"}), timeout=60)); break
        except Exception as e: err = e; time.sleep(3)
    else: raise err
    return {x["ayah"]: x["text"] for x in (j["ayahs"] if isinstance(j, dict) else j)}

if mode == "text":                                            # what the text is like
    import difflib
    B = load_text(); pre = {}; grp = []; lead = []; ch = {}; key = lambda t: re.sub(r"\W+|_", "", t)
    for (s, a), t in B.items():
        for c in t: ch[c] = ch.get(c, 0) + 1
        m = re.match(r"^[\d\u0660-\u0669\u06F0-\u06F9\s\-–،]+", t)
        if m and m[0].strip(): pre.setdefault(re.sub(r"[\d\u0660-\u0669\u06F0-\u06F9]+", "9", m[0]).strip(), []).append(f"{s}:{a} {m[0].strip()}")
        if (s, a + 1) in B and key(t) and key(t) == key(B[(s, a + 1)]): grp.append(f"{s}:{a}")
        for m in re.finditer(r"(?:فقال|قال)(?: سبحانه| تعالى| الله)*\s*:", t): lead.append((s, a, m.start(), len(t)))
    print("MT ayahs", len(B), "empty", [f"{s}:{a}" for (s, a), t in B.items() if not t][:40]); print("MT numbers in front", {k: (len(v), v[:6]) for k, v in pre.items()}); print("MT same as the next ayah", len(grp), grp[:60])
    print("MT signs", {c: n for c, n in sorted(ch.items()) if not ("\u0621" <= c <= "\u0652")}); print("MT lines inside", sum("\n" in t for t in B.values()), [f"{s}:{a}" for (s, a), t in B.items() if "\n" in t][:20])
    L = [(s, a) for s, a, i, n in lead if i < 260 and i < n - 20]; print("MT 'he said:' near the start", len(L), L[:30]); L2 = [(s, a) for s, a, i, n in lead if i >= n - 20]; print("MT 'he said:' at the end", len(L2), L2[:30])
    for q in os.environ.get("SHOW", "").split(","):
        if ":" in q: s, a = map(int, q.split(":")); t = B[(s, a)].replace("\n", " ⏎ "); print("MT", q, t[:330], "……", t[-90:]); print("MT   ", tokens(B[(s, a)])[:12])
    bare = lambda w: re.sub(r"[^\u0621-\u064A]", "", w); same = part = other = nw = dw = 0; many = []; miss = []; ex = []
    for s in range(1, 115):
        O = base_text(s)
        for a in range(1, N[s - 1] + 1):
            x = [w for w in map(bare, tokens(re.sub(r"^[\d\u0660-\u0669\u06F0-\u06F9\s\-–،]+", "", B[(s, a)]))) if w]; y = [w for w in map(bare, tokens(re.sub(r"^[\d\u0660-\u0669\u06F0-\u06F9\s\-–،]+", "", O.get(a) or ""))) if w]; nw += len(x)
            if not y: miss.append(f"{s}:{a}"); continue
            op = [o for o in difflib.SequenceMatcher(None, y, x, autojunk=False).get_opcodes() if o[0] != "equal"]; d = sum(max(o[2] - o[1], o[4] - o[3]) for o in op); dw += d
            if not op: same += 1
            else:
                part += 1
                if len(ex) < 24 and (s * 7 + a) % 11 == 0: ex.append((f"{s}:{a}", [(" ".join(y[o[1]:o[2]]), " ".join(x[o[3]:o[4]])) for o in op][:4]))
                if d > .4 * len(x) + 3: many.append((f"{s}:{a}", d, len(x)))
    print(f"MT against the older text: words {nw}; same words {same} ayahs, changed {part} ayahs with {dw} words, not there {len(miss)} {miss[:40]}; very different {len(many)} {many[:40]}")
    for e in ex: print("MT    ", e)

# ---------------------------------------------------------------- text and sound together
if mode == "place":
    sys.path.insert(0, "scripts"); import torch, torchaudio, edlib
    from align2 import greedy, force2, refine_repeats, words, norm, vocab, BLANK, LEAD, BASMALA
    TX = load_text(); tag = args[0]; out = {}; os.makedirs("data/parts", exist_ok=True)
    ONE = {"أ": "الف", "ا": "الف", "ب": "با", "ت": "تا", "ث": "ثا", "ج": "جيم", "ح": "حا", "د": "دال", "ر": "را", "ع": "عين", "ك": "كاف", "ل": "لام", "م": "ميم", "ه": "ها", "ي": "يا"}
    def said(w, s, a):
        """the letters of a shown word as they are read"""
        w = w.replace("ﷺ", " صلى الله عليه وسلم ").replace("ﷻ", " جل جلاله "); q = re.sub(r"[^\u0621-\u064A\u0671 ]", "", re.sub(r"[\u064B-\u065F\u0670]", "", w)).strip()
        if q in NAMES and (s in OPEN and a <= 2 or "(" in w and s in OPEN): return norm(NAMES[q].replace(" ", ""))
        if q in NAMES and "(" in w: return norm(NAMES[q].replace(" ", ""))
        if q == "إلخ" or q == "الخ": return norm("الياخره")
        if q in ONE and len(q) == 1: return norm(ONE[q])
        return norm(q.replace(" ", ""))
    def force3(em, f0, f1, wl):
        """forced alignment -> first and last frame and certainty of every word"""
        toks = [vocab[c] for w in wl for c in w]; own = [i for i, w in enumerate(wl) for _ in w]; f0, f1 = max(0, int(f0)), min(em.shape[0], int(f1))
        if not toks or f1 - f0 < len(toks) + sum(a == b for a, b in zip(toks, toks[1:])) + 2: return None
        ali, sc = torchaudio.functional.forced_align(em[f0:f1].unsqueeze(0), torch.tensor([toks], dtype=torch.int32), blank=BLANK); sp = torchaudio.functional.merge_tokens(ali[0], sc[0].exp(), blank=BLANK)
        st, en, q = [None] * len(wl), [None] * len(wl), [[] for _ in wl]
        for z, i in zip(sp, own):
            if st[i] is None: st[i] = f0 + z.start
            en[i] = f0 + z.end; q[i].append(float(z.score))
        return st, en, [float(np.mean(v)) if v else None for v in q]
    def quiet_runs(rms):
        thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); q = np.concatenate([[False], rms < thr, [False]]); d = np.diff(q.astype(np.int8)); a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = b - a >= 6
        return a[k], b[k], thr
    show = {}
    for q in os.environ.get("SHOW", "").split(","):
        if ":" in q: s_, a_ = q.split(":"); lo, _, hi = a_.partition("-"); show.setdefault(int(s_), set()).update(range(int(lo), int(hi or lo) + 1))
    key = lambda t: re.sub(r"\W+|_", "", t)
    for s in map(int, args[1].split(",")):
        t0 = time.time(); z = np.load(f"em/{s}.npz"); em = torch.from_numpy(z["em"].astype(np.float32)); rms = z["rms"]; info = json.loads(str(z["info"])); T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]; n_ = N[s - 1]
        clean = {a: re.sub(r"^[\d\u0660-\u0669\u06F0-\u06F9\s\-–،]+", "", TX[(s, a)]) for a in range(1, n_ + 1)}
        # the units in the order in which they are read: basmala, then each ayah (or some together) and the explanation of them
        U = [] if s in (1, 9) else [("b", 0, list(BASMALA))]; G = []; a = 1
        while a <= n_:
            b = a
            while b < n_ and key(clean[b + 1]) == key(clean[a]) and key(clean[a]): b += 1
            G.append((a, b)); U += [("r", c, words(s, c)) for c in range(a, b + 1)]; W = tokens(clean[b]); U.append(("t", b, [said(w, s, b) for w in W], W)); a = b + 1
        ref = "".join("".join(u[2]) for u in U); off = np.cumsum([0] + [sum(map(len, u[2])) for u in U]); hyp, hf = greedy(em); hf = np.array(hf)
        r = edlib.align(ref, hyp, mode="HW", task="path"); hi = r["locations"][0][0]; ri = 0; at = np.full(len(ref), -1); runs = []          # at: the letter heard for each letter of the text
        for num, op in re.findall(r"(\d+)([=XIDM])", r["cigar"]):
            n = int(num)
            if op in "=XM":
                at[ri:ri + n] = np.arange(hi, hi + n)
                if op == "=" and n >= 3: runs.append((ri, ri + n, hi, hi + n))
                ri += n; hi += n
            elif op == "I": ri += n
            else: hi += n
        right = np.zeros(len(ref), bool)
        for a0, a1, _, _ in runs: right[a0:a1] = True
        unit = lambda i: U[max(0, int(np.searchsorted(off, i, "right")) - 1)]; nm = lambda u: {"b": "basmala", "r": f"{s}:{u[1]} recited", "t": f"{s}:{u[1]} explained"}[u[0]]
        extra, unread = [], []
        for (a0, a1, h0, h1), (b0, b1, g0, g1) in zip(runs, runs[1:]):
            dr, dh = b0 - a1, g0 - h1
            if dh - dr >= 12: extra.append((round(hf[h1] / FPS, 1), dh - dr, nm(unit(a1 - 1)), nm(unit(b0)), hyp[h1:g0][:90]))
            if dr - dh >= 12: unread.append((round(hf[min(h1, len(hf) - 1)] / FPS, 1), dr - dh, nm(unit(a1)), ref[a1:b0][:90]))
        qa, qb, thr = quiet_runs(rms); B = []                                              # B: (end of the unit before, start of the unit) at every border
        def ends(k):
            """frames of the first and the last letter heard of a unit"""
            i = [v for v in at[off[k]:off[k + 1]] if v >= 0]; return (int(hf[i[0]]), int(hf[i[-1]])) if i else None
        E_ = [ends(k) for k in range(len(U))]
        for k in range(1, len(U)):
            p = next((E_[j][1] for j in range(k - 1, -1, -1) if E_[j]), 0); f = next((E_[j][0] for j in range(k, len(U)) if E_[j]), T - 1); i0, i1 = np.searchsorted(qb, p - 12), np.searchsorted(qa, f + 14); C = [(int(qa[i]), int(qb[i])) for i in range(i0, i1)]
            C = [(u_, v_) for u_, v_ in C if v_ > p - 12 and u_ < f + 14]
            if not C: m = max(p + 1, (p + f) // 2); B.append((m, m + 1, 0)); continue
            if f - p > 150: C = [c for c in C if c[1] - c[0] >= 12][-3:] or C[-1:]
            c = max(C, key=lambda c: c[1] - c[0]); B.append((c[0], c[1], c[1] - c[0]))
        f0 = E_[0][0] if E_[0] else 0; i = np.searchsorted(qb, f0 + 8) - 1; first = int(qb[i]) if i >= 0 else 0; last = int(np.nonzero(rms > thr)[0][-1]) + 20
        S0 = [first] + [b[1] for b in B]; S1 = [b[0] for b in B] + [min(T, last)]
        segs, w_, r_, x_, cap, low, weak, tight = [None] * n_, [None] * n_, [None] * n_, [0.0] * n_, {}, [], [], []; rec = {}
        for k, u in enumerate(U):
            g0, g1 = max(0, S0[k] - 8), min(T, S1[k] + 8); sure = float(right[off[k]:off[k + 1]].mean()) if off[k + 1] > off[k] else 1
            if sure < .5: low.append((nm(u), round(sure, 2)))
            if k and B[k - 1][2] < 10: tight.append((nm(u), round(B[k - 1][1] / FPS, 1), B[k - 1][2]))
            if u[0] == "r":
                a = u[1]; one = force2(em, g0, g1, u[2]); ev = None
                if one is None: print("   NO ROOM for", nm(u), g0, g1); continue
                rep = refine_repeats(em, rms, thr, u[2], g0, g1)
                if rep:
                    again = force2(em, g0, g1, [u[2][q] for _, q in rep[0]])
                    if again and again[2] - 10 > one[2]: ev = [[round(max(g0 / FPS, f / FPS + LEAD), 2), q] for f, (_, q) in zip(again[0], rep[0])]
                st = [round(max(g0 / FPS, f / FPS + LEAD), 2) for f in one[0]]
                if ev:
                    seen = {}
                    for t_, q in ev: seen.setdefault(q, t_)
                    st = [seen[q] for q in range(len(u[2]))]
                rec[a] = (g0 / FPS, g1 / FPS); w_[a - 1] = st; r_[a - 1] = ev; x_[a - 1] = round(g1 / FPS, 2)
            elif u[0] == "t":
                z3 = force3(em, g0, g1, u[2])
                if z3 is None: print("   NO ROOM for", nm(u), g0, g1, sum(map(len, u[2]))); continue
                st, en, q = z3; nxt = None; T_ = [None] * len(st); Q = [1.0 if v is None else round(v, 2) for v in q]
                for j in range(len(st) - 1, -1, -1): nxt = st[j] if st[j] is not None else nxt; T_[j] = nxt
                T_ = [round(max(g0, (f if f is not None else g1)) / FPS + LEAD, 2) for f in T_]; T_ = list(np.maximum.accumulate(np.maximum(T_, g0 / FPS)).round(2)); cap[str(u[1])] = [[float(v) for v in T_], u[3], Q]
                bad = [j for j, v in enumerate(Q) if v < .1 and len(u[2][j]) > 2]
                if bad: weak.append((u[1], [(u[3][j], Q[j]) for j in bad]))
        for a in range(1, n_ + 1):
            if a not in rec: continue
            nx = next((rec[c][0] for c in range(a + 1, n_ + 1) if c in rec), S1[-1] / FPS); segs[a - 1] = [round(rec[a][0], 2), round(nx, 2)]
        for a, b in G:                                                                     # ayahs explained together: the sound of all but the last is the recitation only
            for c in range(a, b): x_[c - 1] = segs[c - 1][1] if segs[c - 1] else 0
        allq = [v for c in cap.values() for v in c[2]]; rq = [right[off[k]:off[k + 1]].mean() for k, u in enumerate(U) if u[0] == "r" and off[k + 1] > off[k]]; tq = [right[off[k]:off[k + 1]].mean() for k, u in enumerate(U) if u[0] == "t" and off[k + 1] > off[k]]
        print(f"MP {s}: {n_} ayahs in {len(G)} groups, letters wrong {r['editDistance'] / len(ref):.3f}, heard right: recitation p5/p50 {np.percentile(rq, 5):.2f}/{np.median(rq):.2f}, explanation {np.percentile(tq, 5):.2f}/{np.median(tq):.2f}; words sure {np.mean(allq):.2f}, unsure {100 * np.mean(np.array(allq) < .1):.1f} % of {len(allq)}; from {first / FPS:.1f}s, ends {S1[-1] / FPS:.1f} of {info['dur']}, repeats {sum(v is not None for v in r_)} ({time.time() - t0:.0f}s)")
        if low: print("MP    hardly heard:", low[:40])
        if tight: print("MP    no clear pause before:", tight[:40])
        if extra: print(f"MP    said but not in the text ({len(extra)}):"); [print("MP       ", e) for e in extra[:60]]
        if unread: print(f"MP    in the text but not said ({len(unread)}):"); [print("MP       ", e) for e in unread[:60]]
        if weak: print(f"MP    words not heard ({sum(len(v) for _, v in weak)}):", [(a, v[:5]) for a, v in weak[:60]])
        for a in sorted(show.get(s, ())):
            for k, u in enumerate(U):
                if u[1] == a and u[0] != "b": i0, i1 = np.searchsorted(hf, S0[k] - 8), np.searchsorted(hf, S1[k] + 8); print(f"MP    {nm(u)} {S0[k] / FPS:.2f}-{S1[k] / FPS:.2f} heard {hyp[i0:i1][:400]}"); print("MP        words", [(w, float(t)) for w, t in (zip(cap[str(a)][1], cap[str(a)][0]) if u[0] == "t" else zip(u[2], w_[a - 1]))][:60])
        out[str(s)] = {"u": info["u"], "k": info["k"], "segs": segs, "w": w_, "r": r_ if any(r_) else None, "x": x_, "dur": info["dur"], "frames": info["frames"], "sz": info["sz"], "cap": cap}
        sys.stdout.flush(); json.dump(out, open(f"data/parts/mukhtasar_ar__{tag}.json", "w"), ensure_ascii=False, separators=(",", ":"))
