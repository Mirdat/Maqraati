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

if mode in ("place", "text", "dump"):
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

if mode == "dump":                                            # the letters heard with their frames and the pauses, packed, to work on the order of things elsewhere
    import base64, zlib
    sys.path.insert(0, "scripts"); import torch
    from align2 import greedy
    def pack(o): return base64.b64encode(zlib.compress(o, 9)).decode()
    def put(kind, s, b):
        t = pack(b)
        for i in range(0, len(t), 3000): print("MD", kind, s, i // 3000, t[i:i + 3000])
    for s in map(int, args[1].split(",")):
        z = np.load(f"em/{s}.npz"); em = torch.from_numpy(z["em"].astype(np.float32)); rms = z["rms"]; T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]; hyp, hf = greedy(em); hf = np.array(hf)
        thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); q = np.concatenate([[False], rms < thr, [False]]); d = np.diff(q.astype(np.int8)); a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = b - a >= 6
        put("H", s, json.dumps({"hyp": hyp, "hf": np.diff(np.concatenate([[0], hf])).tolist(), "qa": np.diff(np.concatenate([[0], a[k]])).tolist(), "qn": (b - a)[k].tolist(), "T": T, "info": json.loads(str(z["info"]))}, ensure_ascii=False, separators=(",", ":")).encode()); sys.stdout.flush()
    if args[0] == "0":
        import difflib
        B = load_text(); P = {}; bare = lambda t: re.sub(r"^[\d\u0660-\u0669\u06F0-\u06F9\s\-–،]+", "", t)
        for s in range(1, 115):
            O = base_text(s)
            for a in range(1, N[s - 1] + 1):
                x, y = tokens(bare(B[(s, a)])), tokens(bare(O.get(a) or "")); P[f"{s}:{a}"] = [[o[1], o[2] - o[1], x[o[3]:o[4]]] for o in difflib.SequenceMatcher(None, y, x, autojunk=False).get_opcodes() if o[0] != "equal"]
        P = {k: v for k, v in P.items() if v}; print("MT tokens that differ in", len(P), "ayahs, words", sum(max(o[1], len(o[2])) for v in P.values() for o in v)); put("P", 0, json.dumps(P, ensure_ascii=False, separators=(",", ":")).encode())

# ---------------------------------------------------------------- text and sound together
CLEAN = re.compile(r"^[\d\u0660-\u0669\u06F0-\u06F9\s\-–،]+")
def book(s, ed):
    """the words of the 7th edition's explanations: the older open text with what was changed in it (data/mukhtasar7.json); then what the reader says instead, where that differs"""
    T = {int(a): tokens(CLEAN.sub("", t or "")) for a, t in base_text(s).items()}
    for part in ("p", "q"):
        for a in T:
            for i, n, w in reversed(ed[part].get(f"{s}:{a}", [])): T[a][i:i + n] = w
    return T
if mode == "place":
    """scripts/mkh_ar_units.json holds, in the order of reading, [kind, ayah, first word, word after the last, frame of the first letter heard, of the last, (the words said, when not simply one after the other)]:
       b basmala, l a sentence that leads to an ayah, r its recitation, t its explanation"""
    sys.path.insert(0, "scripts"); import torch, torchaudio
    from align2 import force2, refine_repeats, words, norm, vocab, BLANK, LEAD, BASMALA
    UN = json.load(open("scripts/mkh_ar_units.json")); ED = json.load(open("data/mukhtasar7.json")); tag = args[0]; out = {}; os.makedirs("data/parts", exist_ok=True)
    N = [len(s) for s in json.load(open("data/qpc_words.json"))]
    ONE = {"أ": "الف", "ا": "الف", "ب": "با", "ت": "تا", "ث": "ثا", "ج": "جيم", "ح": "حا", "د": "دال", "ر": "را", "ع": "عين", "ك": "كاف", "ل": "لام", "م": "ميم", "ه": "ها", "ي": "يا"}
    def said(w, s, a, i):
        """the letters of a shown word as they are read"""
        if f"{s}:{a}:{i}" in UN["said"]: return "".join(norm(x) for x in UN["said"][f"{s}:{a}:{i}"].split())
        w = w.replace("ﷺ", " صلى الله عليه وسلم ").replace("ﷻ", " جل جلاله "); q = re.sub(r"[^\u0621-\u064A\u0671 ]", "", re.sub(r"[\u064B-\u065F\u0670]", "", w)).strip()
        if q in NAMES and (s in OPEN and a <= 2 or "(" in w): return norm(NAMES[q].replace(" ", ""))
        if q in ("إلخ", "الخ"): return norm("الياخره")
        if q in ONE: return norm(ONE[q])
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
    show = {}
    for q in os.environ.get("SHOW", "").split(","):
        if ":" in q: s_, a_ = q.split(":"); lo, _, hi = a_.partition("-"); show.setdefault(int(s_), set()).update(range(int(lo), int(hi or lo) + 1))
    for s in map(int, args[1].split(",")):
        t0 = time.time(); z = np.load(f"em/{s}.npz"); em = torch.from_numpy(z["em"].astype(np.float32)); rms = z["rms"]; info = json.loads(str(z["info"])); T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]; n_ = N[s - 1]
        BK = book(s, ED); U = UN["u"][str(s)]; K = len(U); nm = lambda u: {"b": "basmala", "l": "before ", "r": "recited ", "t": "explained "}[u[0]] + (f"{s}:{u[1]}" if u[1] else "")
        thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); q = np.concatenate([[False], rms < thr, [False]]); d = np.diff(q.astype(np.int8)); qa, qb = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = qb - qa >= 6; qa, qb = qa[k], qb[k]
        soft = np.convolve(rms, np.ones(5) / 5, "same")
        def border(p, f):
            """between the last letter of one thing at frame p and the first of the next at f: the longest pause, or the quietest place"""
            C = [(max(int(qa[i]), p + 1), min(int(qb[i]), f + 10)) for i in range(np.searchsorted(qb, p - 12), np.searchsorted(qa, f + 14)) if qb[i] > p + 2 and qa[i] < f + 6]; C = [c for c in C if c[1] - c[0] >= 5]
            if C: c = max(C, key=lambda c: c[1] - c[0]); return c[0], c[1], c[1] - c[0]
            u_, v_ = p + 4, max(p + 6, f - 2); m = u_ + int(soft[u_:v_].argmin()); return m, min(m + 2, f), 0
        F0, F1 = [u[4] for u in U], [u[5] for u in U]; B = []; quiet = []
        for k in range(1, K):
            if F0[k] < 0: F0[k] = F1[k] = F1[k - 1] + 8; quiet.append(k)                       # a word that the listener did not write down: it lies in the gap
            B.append(border(F1[k - 1], F0[k]))
        for k in quiet:                                                                      # ... between the last word before it and the first one after it, all three put on the sound together
            ltr = lambda u: BASMALA if u[0] == "b" else words(s, u[1])[u[2]:u[3]] if u[0] == "r" else [said(BK[u[1]][i], s, u[1], i) for i in range(u[2], u[3])]
            wl = [ltr(U[k - 1])[-1]] + ltr(U[k]) + [ltr(U[k + 1])[0]]; r3 = force3(em, F1[k - 1] - 130, F0[k + 1] + 50, wl); lv = [round(float(v), 3) for v in soft[F1[k - 1] - 130:F0[k + 1] + 50:10]]
            print("MP    not heard:", nm(U[k]), "words", [(w, round(a_ / FPS, 2), round(b_ / FPS, 2), round(c_, 2)) for w, a_, b_, c_ in zip(wl, *r3)], "from", (F1[k - 1] - 130) / FPS, "loud", lv)
            B[k - 1] = border(r3[1][0], r3[0][1]); B[k] = border(r3[1][-2], r3[0][-1])
        i = np.searchsorted(qb, F0[0] + 8) - 1; first = int(qb[i]) if i >= 0 else 0; last = int(np.nonzero(rms > thr)[0][-1]) + 20
        S0 = [first] + [b[1] for b in B]; S1 = [b[0] for b in B] + [min(T, last)]
        # a stretch that is left out (the same explanation read twice by mistake): the first of the two pauses around it closes what came before, the second opens what follows
        for k in range(1, K):
            if F0[k] - F1[k - 1] > 400 and k not in quiet: e, o = border(F1[k - 1], F1[k - 1] + 60), border(F0[k] - 60, F0[k]); S1[k - 1], S0[k] = e[0], o[1]; print(f"MP    left out: {S1[k - 1] / FPS:.1f}-{S0[k] / FPS:.1f} between {nm(U[k - 1])} and {nm(U[k])}")
        pad = lambda k, side: min(8, (B[k - 1][2] if k else 16) // 2) if side == 0 else min(8, (B[k][2] if k < K - 1 else 16) // 2)
        G = [(max(0, S0[k] - pad(k, 0)), min(T, S1[k] + pad(k, 1))) for k in range(K)]; W = {}; RE = {}; low = []; qs = []
        for k, u in enumerate(U):
            g0, g1 = G[k]; a = u[1]; seq = u[6] if len(u) > 6 and u[6] else list(range(u[2], u[3]))
            if u[0] == "b": continue
            if u[0] == "r":
                wl = words(s, a)[u[2]:u[3]]; one = force2(em, g0, g1, wl); ev = None
                if one is None: print("MP    NO ROOM for", nm(u), g0, g1); continue
                rep = refine_repeats(em, rms, thr, wl, g0, g1)
                if rep:
                    again = force2(em, g0, g1, [wl[q] for _, q in rep[0]])
                    if again and again[2] - 10 > one[2]: ev = [[round(max(g0 / FPS, f / FPS + LEAD), 2), q + u[2]] for f, (_, q) in zip(again[0], rep[0])]
                W[k] = ev or [[round(max(g0 / FPS, f / FPS + LEAD), 2), q + u[2]] for q, f in enumerate(one[0])]; RE[k] = bool(ev)
            else:
                X = UN["leads"][f"{s}:{a}"] if u[0] == "l" else BK[a]; sd = [said(X[i], s if u[0] == "t" else 99, a if u[0] == "t" else 9, i) for i in seq]; r3 = force3(em, g0, g1, sd)
                if r3 is None: print("MP    NO ROOM for", nm(u), g0, g1, sum(map(len, sd))); continue
                st, en, q = r3; nxt = g1; tt = [None] * len(st)
                for j in range(len(st) - 1, -1, -1): nxt = st[j] if st[j] is not None else nxt; tt[j] = nxt
                tt = np.maximum.accumulate([max(g0 / FPS, f / FPS + LEAD) for f in tt]).round(2); W[k] = [[float(t), i] for t, i in zip(tt, seq)]; v = [x for x in q if x is not None]; qs += v
                if np.mean(v) < .8: low.append((nm(u), round(float(np.mean(v)), 2)))
                bad = [(X[i], round(x, 2)) for i, x, c in zip(seq, q, sd) if x is not None and x < .1 and len(c) > 2]
                if bad: low.append((nm(u), bad[:5]))
        # what belongs to an ayah, and how its parts follow each other
        segs, w_, r_, x_, cap, hop, own = [None] * n_, [None] * n_, [None] * n_, [0.0] * n_, {}, {}, {}; nr = 0
        for k, u in enumerate(U):
            if u[0] != "b": own.setdefault(u[1], []).append(k)
        ST = lambda k: round(G[k][0] / FPS, 2)
        EN = lambda k: round((G[k + 1][0] if k + 1 < K and S0[k + 1] - S1[k] < 400 else G[k][1]) / FPS, 2)
        for a, ks in own.items():
            segs[a - 1] = [ST(ks[0]), EN(ks[-1])]; gaps = [(p, q) for p, q in zip(ks, ks[1:]) if q != p + 1]
            if len(gaps) > 1: print("MP    more than one jump in", f"{s}:{a}", gaps)
            if gaps: p, q = gaps[0]; hop[str(a)] = [round(G[p][1] / FPS, 2), ST(q)]
            R = [k for k in ks if U[k][0] == "r" and k in W]; C = [k for k in ks if U[k][0] in "lt" and k in W]
            if not R: print("MP    no recitation for", f"{s}:{a}"); continue
            ev = []; rep = any(RE[k] for k in R)
            for k in ks:
                if k in R: ev += W[k]
                elif k < R[-1]: ev.append([ST(k), -1]); rep = True                                  # something else is read before (the rest of) the ayah
            seen = {}
            for t, i in ev:
                if i >= 0: seen.setdefault(i, t)
            w_[a - 1] = [seen[i] for i in range(len(seen))]; r_[a - 1] = ev if rep else None; nr += any(RE[k] for k in R); x_[a - 1] = round(G[R[-1]][1] / FPS, 2)
            if len(seen) != len(words(s, a)): print("MP    words missing in", f"{s}:{a}", len(seen), len(words(s, a)))
            nl = len(UN["leads"].get(f"{s}:{a}", [])); ev = [[t, i + (nl if U[k][0] == "t" else 0)] for k in C for t, i in W[k]]
            if any(q[0] < p[0] - .001 for p, q in zip(ev, ev[1:])): print("MP    times go back in", f"{s}:{a}")
            if ev: cap[str(a)] = [ev[0][0], [round((q[0] - p[0]) * 100) for p, q in zip(ev, ev[1:])]] + ([[i for _, i in ev]] if [i for _, i in ev] != list(range(nl + len(BK[a]))) else [])
        miss = [a for a in range(1, n_ + 1) if segs[a - 1] is None]; order_ = [segs[a][0] for a in range(n_) if segs[a]]
        print(f"MP {s}: {n_} ayahs{' MISSING ' + str(miss) if miss else ''}, {len(cap)} explained by themselves; words sure {np.mean(qs):.3f}, unsure {100 * np.mean(np.array(qs) < .1):.2f} % of {len(qs)}; from {segs[0][0]}s, ends {segs[-1][1]} of {info['dur']}; repeats {nr}, leading sentences {sum(u[0] == 'l' for u in U)}, jumps {hop}, without a pause {sum(b[2] == 0 for b in B)} of {len(B)} ({time.time() - t0:.0f}s)")
        if low: print("MP    unsure:", low[:40])
        if order_ != sorted(order_): print("MP    ayahs out of order", [a + 1 for a in range(1, n_) if segs[a][0] < segs[a - 1][0]][:20])
        for a in sorted(show.get(s, ())): print(f"MP    {s}:{a} seg {segs[a - 1]} x {x_[a - 1]} j {hop.get(str(a))}\nMP        r {[(i, t) for t, i in (r_[a - 1] or [[t, i] for i, t in enumerate(w_[a - 1])])]}\nMP        cap {cap.get(str(a))}")
        out[str(s)] = {"u": info["u"], "k": info["k"], "segs": segs, "w": w_, "r": r_ if any(r_) else None, "x": x_, "dur": info["dur"], "frames": info["frames"], "sz": info["sz"], "j": hop or None, "cap": cap, "n": {str(a): next(b for b in range(a + 1, n_ + 1) if str(b) in cap) for a in range(1, n_ + 1) if str(a) not in cap} or None}
        sys.stdout.flush(); json.dump(out, open(f"data/parts/mukhtasar_ar__{tag}.json", "w"), ensure_ascii=False, separators=(",", ":"))

if mode == "merge":                                           # the parts -> what the app reads
    UN = json.load(open("scripts/mkh_ar_units.json")); D = {}; os.makedirs("data/cap/mukhtasar_ar", exist_ok=True)
    for f in glob.glob("parts/**/*.json", recursive=True): D.update(json.load(open(f)))
    if len(D) != 114: raise SystemExit(f"only {len(D)} surahs")
    for s in sorted(D, key=int):
        e = D[s]; c = {"a": e.pop("cap")}; n = e.pop("n", None); L = {k.split(":")[1]: " ".join(v) for k, v in UN["leads"].items() if k.startswith(s + ":")}
        if L: c["l"] = L
        if n: c["n"] = n
        json.dump(c, open(f"data/cap/mukhtasar_ar/{s}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    old = json.load(open("data/mukhtasar_ar.json")) if os.path.exists("data/mukhtasar_ar.json") else {}
    json.dump({s: {k: v for k, v in D[s].items() if v is not None} for s in sorted(D, key=int)}, open("data/mukhtasar_ar.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("MP merged", len(D), "surahs,", os.path.getsize("data/mukhtasar_ar.json"), "bytes; explanations", sum(os.path.getsize(f) for f in glob.glob("data/cap/mukhtasar_ar/*.json")), "bytes; hours", round(sum(e["dur"] for e in D.values()) / 3600, 1))
