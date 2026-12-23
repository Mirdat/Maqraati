"""A mushaf cut at mp3quran's own ayah times, for recitations that are too slow and rich (mujawwad) for the listener to find the ayahs
by itself; the words are then placed inside each ayah.
  mqmushaf.py index <rec> <read id>     data/<rec>.json: ayah times and byte ranges
  mqmushaf.py words <rec> <i>/<n>       data/parts/<rec>__<i>.json: word times, with how sure they are
  mqmushaf.py calib <quran.com reciter> <surahs>     how far the word times are off, by how sure they are
  mqmushaf.py merge <rec> <least sure>  put the parts into data/<rec>.json; an ayah that is not sure enough gets no word times"""
import glob, json, os, sys, time, urllib.request
mode, args, sys.argv = sys.argv[1], sys.argv[2:], ["mqmushaf", "-"]
if mode == "merge":
    rec, least = args[0], float(args[1]); D = json.load(open(f"data/{rec}.json")); P = {}
    for f in glob.glob(f"parts/**/{rec}__*.json", recursive=True): P.update(json.load(open(f)))
    n = sure = grp = 0
    for s, rows in P.items():
        e = D[s]; N = len(e["segs"]); e["w"], R = [None] * N, [None] * N
        for a, c in rows.items():
            i = int(a) - 1; n += 1
            if c["p"] < least: continue
            sure += 1; ev = c["ev"]; ks = [k for _, k in ev]; grp += -1 in ks; first = {}
            for t, k in ev: first.setdefault(k, t)
            K = max(ks) + 1; e["w"][i] = [first[k] for k in range(K)]
            if ks != list(range(K)): R[i] = ev
        e["r"] = R
        if not any(R): e.pop("r")
    json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print(rec, "surahs", len(P), "ayahs", n, "with word times", sure, "| with earlier ayahs read again inside", grp); raise SystemExit
sys.path.insert(0, "scripts")
import numpy as np
from align2 import get, decode, emissions, force, force2, refine_repeats, rms_frames, words, mp3_index, byte_range, src_surah, QPC, SR, FPS, LEAD

def place(x, t0, t1, s, a, slow):
    """-> events [[time, word]] (word -1: the reader is in an earlier ayah that he reads again), how sure, which reading"""
    y = x[int(t0 * SR):int(t1 * SR)]; em = emissions(y); n = em.shape[0]; W = words(s, a); N = len(W)
    rms = rms_frames(y); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    H = {"one": [(a, k) for k in range(N)]}; out = refine_repeats(em, rms, thr, W, 0, n)
    if out: H["repeats"] = [(a, k) for _, k in out[0]]
    if slow:                                                          # much too long: earlier ayahs may be read again with this one
        for m in range(1, min(13, a)): H[f"again from {a - m}"] = [(a, k) for k in range(N)] + [(b, k) for b in range(a - m, a + 1) for k in range(len(words(s, b)))]
    sc = {}
    for h, seq in H.items():
        r = force2(em, 0, n, [words(s, b)[k] for b, k in seq])
        if r: sc[h] = (r[2] - (0 if h == "one" else 10 if h == "repeats" else 25), r)
    if not sc: return None
    h = max(sc, key=lambda v: sc[v][0]); seq, r = H[h], sc[h][1]; p = force(em, 0, n, [words(s, b)[k] for b, k in seq])[2]; ev = []
    for (b, k), f in zip(seq, r[0]):
        t = round(max(t0, t0 + f / FPS + LEAD), 2); k = k if b == a else -1
        if not (k == -1 and ev and ev[-1][1] == -1): ev.append([t, k])
    return ev, round(p, 3), h

if mode == "index":
    rec, read = args; D = {}; odd = []
    for s in range(1, 115):
        for k in range(5):
            try: j = json.load(urllib.request.urlopen(urllib.request.Request(f"https://mp3quran.net/api/v3/ayat_timing?surah={s}&read={read}", headers={"User-Agent": "Mozilla/5.0"}), timeout=60)); break
            except Exception as ex: j = None; time.sleep(3 * (k + 1))
        u, ranges = src_surah(rec, s); data = get(u); offs, sr = mp3_index(data); dur = len(offs) * 1152 / sr; T = {v["ayah"]: (v["start_time"] / 1000, v["end_time"] / 1000) for v in j or []}; N = len(QPC[s - 1])
        segs = [list(T[a]) if a in T and T[a][1] > T[a][0] else None for a in range(1, N + 1)]
        if None in segs or any(segs[i][0] < segs[i - 1][0] for i in range(1, N)) or segs[-1][1] > dur + 2 or segs[-1][1] < .7 * dur: odd.append((s, N, sum(g is None for g in segs), segs[-1], round(dur, 1)))
        segs = [g and [round(max(0, g[0]), 2), round(min(dur, g[1]), 2)] for g in segs]
        for i in range(1, N):
            if segs[i] and segs[i - 1] and segs[i - 1][1] > segs[i][0]: segs[i - 1][1] = segs[i][0]
        e = D[str(s)] = {"u": u, "segs": segs, "dur": round(dur, 2), "frames": len(offs), "sz": len(data)}
        if ranges: e["b"] = [g and byte_range(offs, sr, len(data), g) for g in segs]
        print(s, N, "ayahs,", round(dur / 60, 1), "min, first", segs[0], "last", segs[-1], flush=True)
    json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":")); print("ODD:", odd)
elif mode == "words":
    rec, (i, n) = args[0], map(int, args[1].split("/")); D = json.load(open(f"data/{rec}.json")); load = [0] * n; mine = []
    for s in sorted(D, key=lambda s: -D[s]["dur"]):
        j = load.index(min(load)); load[j] += D[s]["dur"]
        if j == i: mine.append(s)
    out = {}; os.makedirs("data/parts", exist_ok=True); L = lambda s, a: max(1, sum(len(w) for w in words(int(s), a)))
    for s in sorted(mine, key=lambda s: D[s]["dur"]):
        t_ = time.time(); e = D[s]; x = decode(get(e["u"])); pace = [(g[1] - g[0]) / L(s, a) for a, g in enumerate(e["segs"], 1) if g]; med = float(np.median(pace)); rows = out[s] = {}; kinds = {}
        for a, g in enumerate(e["segs"], 1):
            if not g: continue
            r = place(x, g[0], g[1], int(s), a, (g[1] - g[0]) / L(s, a) > 1.5 * med)
            if r: rows[str(a)] = {"ev": r[0], "p": r[1]}; kinds.setdefault(r[2], []).append(a)
        print(f"{s}: {len(rows)} ayahs, sure {np.percentile([v['p'] for v in rows.values()], [10, 50, 90]).round(2).tolist()}, repeats {len(kinds.get('repeats', []))}, {({k: v for k, v in kinds.items() if k.startswith('again')})} ({time.time() - t_:.0f}s for {e['dur']:.0f}s)", flush=True)
        json.dump(out, open(f"data/parts/{rec}__{i}.json", "w"), separators=(",", ":"))
elif mode == "calib":
    P, E, F = [], [], []
    for s in map(int, args[1].split(",")):
        d = json.loads(get(f"https://api.qurancdn.com/api/qdc/audio/reciters/{args[0]}/audio_files?chapter={s}&segments=true"))["audio_files"][0]; x = decode(get(d["audio_url"]))
        for v in d["verse_timings"]:
            a = int(v["verse_key"].split(":")[1]); g = (v["timestamp_from"] / 1000, v["timestamp_to"] / 1000); r = place(x, *g, s, a, False)
            if not r: continue
            ref = [(q[0] - 1, q[1] / 1000) for q in v.get("segments") or [] if len(q) >= 3]; first = {}
            for t, k in r[0]: first.setdefault(k, t)
            err = [abs(first[k] - t) for k, t in dict(reversed(ref)).items() if k in first]
            if err: P.append(r[1]); E.append(float(np.mean(np.array(err) > .6))); F.append(float(np.median(err)))
        print(s, "done", len(P), flush=True)
    P, E, F = map(np.array, (P, E, F))
    for lo, hi in ((0, .1), (.1, .2), (.2, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, 1.01)):
        m = (P >= lo) & (P < hi)
        if m.any(): print(f"sure {lo:.1f}-{hi:.1f}: {m.sum():4d} ayahs, words off by more than 0.6 s: {E[m].mean() * 100:5.1f} %, median error {np.median(F[m]):.2f} s, ayahs with over 20 % off {np.mean(E[m] > .2) * 100:.0f} %")
