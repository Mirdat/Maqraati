"""Cut chosen ayahs again after listening: the words that are really read in a stretch of the recording are given, in order and with
the repeats, and their times are found again by forced alignment. scripts/recut.json is a list of
  {"rec", "s", "win": [t0, t1], "read": [[ayah, [word, word, ...]], ...]}   word = its place in the ayah, from 0
  {"rec", "s", "a", "flat": 1}                                              the marked repeat is not one
     optional "start": {ayah: time} where its voice starts, when the model hears a long vowel late
  {"rec", "s", "a", "win", "cmp": [read, read, ...]}                        only prints which reading fits the sound better
Writes data/<rec>.json, with the byte ranges of the new cuts for the servers that allow them."""
import json, sys
sys.path.insert(0, "scripts")
import numpy as np
only, sys.argv = sys.argv[1:], ["recut", "-"]      # align2 reads its mode from the command line
from align2 import get, decode, emissions, force2, words, rms_frames, mp3_index, byte_range, SR, FPS

last = [None, None, None]
def sound(u):
    if last[0] != u: d = get(u); last[:] = [u, d, decode(d)]
    return last[1], last[2]

def times(x, t0, t1, s, read):
    """-> [(ayah, word, start, end)], score, and the voice (loud or not) of every frame"""
    y = x[int(t0 * SR):int(t1 * SR)]; em = emissions(y); W = [(a, k) for a, ks in read for k in ks]
    r = force2(em, 0, em.shape[0], [words(s, a)[k] for a, k in W])
    rms = rms_frames(y); thr = max(np.percentile(rms, 75) * .07, np.percentile(rms, 8) * 2.5)
    return [(a, k, t0 + p / FPS, t0 + q / FPS) for (a, k), p, q in zip(W, r[0], r[1])], r[2], rms >= thr

jobs = [j for j in json.load(open("scripts/recut.json")) if not only or j["rec"] in only]
for rec in dict.fromkeys(j["rec"] for j in jobs):
    D = json.load(open(f"data/{rec}.json")); write = False
    for j in (j for j in jobs if j["rec"] == rec):
        if j.get("flat"):                       # only the repeat is wrong, the cut is right
            e = D[str(j["s"])]; R = [r or [] for r in e["r"]]; print(f"{rec} {j['s']}:{j['a']} no repeat: {R[j['a'] - 1]}", flush=True); R[j["a"] - 1] = []; write = True
            if any(R): e["r"] = R
            else: e.pop("r", None)
            continue
        s, (t0, t1) = j["s"], j["win"]; e = D[str(s)]; u = (e["fs"][e["f"][j["a"] - 1]] if "fs" in e else e)["u"]; data, x = sound(u)
        if "cmp" in j:
            for read in j["cmp"]:
                T, sc, _ = times(x, t0, t1, s, read); print(f"{rec} {s} {read}: {sc:.1f}  " + " ".join(f"{a}.{k}@{p:.2f}" for a, k, p, _ in T), flush=True)
            continue
        T, sc, V = times(x, t0, t1, s, j["read"]); write = True; R = e.get("r") or [[] for _ in e["segs"]]; R = [r or [] for r in R]
        loud = lambda t: V[min(len(V) - 1, max(0, int((t - t0) * FPS)))]
        # a word after a pause starts where the voice starts (a long vowel at the start is heard late by the model)
        S = []
        for i, (a, k, p, q) in enumerate(T):
            lo = T[i - 1][3] if i else t0; f0, f = int((lo - t0) * FPS), int((p - t0) * FPS); g = f
            while g > f0 and V[g - 1]: g -= 1
            if str(a) in j.get("start", {}) and k == 0 and not any(t[0] == a for t in T[:i]): S.append(j["start"][str(a)]); continue
            S.append(t0 + g / FPS if g > f0 + 5 and f - g < 4.5 * FPS and not V[max(f0, g - 8):g].any() else p)
        for a, ks in j["read"]:
            ix = [i for i, t in enumerate(T) if t[0] == a]; N = len(e["w"][a - 1]); w, r, seg = list(e["w"][a - 1]), list(R[a - 1]), list(e["segs"][a - 1]); old = (seg[:], w[:3])
            head = T[ix[0]][1] == 0; tail = T[ix[-1]][1] == N - 1
            seen = {}
            for i in ix: seen.setdefault(T[i][1], round(S[i], 2))
            for k, t in seen.items(): w[k] = t
            ev = [[round(S[i], 2), T[i][1]] for i in ix]; f, l = S[ix[0]], T[ix[-1]][3]
            old_ev = [list(v) for v in r] if r else [[t, k] for k, t in enumerate(e["w"][a - 1])]
            before = [v for v in old_ev if v[0] < t0 and v[0] < f - .05] if not head else []      # what was read outside the window stays
            after = [v for v in old_ev if v[0] >= t1 - .06 and v[0] > S[ix[-1]] + .05] if not tail else []
            full = before + ev + after; r = full if [k for _, k in full] != list(range(N)) else []
            if head: seg[0] = round(max(t0, S[ix[0]] - .1), 2)
            if tail:
                nx = S[ix[-1] + 1] - .1 if ix[-1] + 1 < len(T) else t1; g = min(len(V), int((nx - t0) * FPS)); g0 = int((l - t0) * FPS)
                while g > g0 and not V[g - 1]: g -= 1
                seg[1] = round(min(nx, t0 + g / FPS + .12), 2)
            e["segs"][a - 1], e["w"][a - 1], R[a - 1] = seg, w, r
            if e.get("b"): offs, sr = mp3_index(data); e["b"][a - 1] = byte_range(offs, sr, len(data), seg)
            print(f"{rec} {s}:{a}  {old[0]} -> {seg}  words {[round(t, 2) for t in w]}  repeats {r}", flush=True)
        if any(R): e["r"] = R
        else: e.pop("r", None)
        print(rec, s, "score", round(sc, 1), "| cuts that overlap:", [k + 1 for k in range(1, len(e["segs"])) if e["segs"][k] and e["segs"][k - 1] and e["segs"][k][0] < e["segs"][k - 1][1] - .011], flush=True)
    if write: json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
