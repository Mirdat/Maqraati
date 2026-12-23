"""Shared by recut.py and edgecheck.py: lay the words that are really read in a stretch of a recording on its sound, and put the times into the mushaf."""
import json, sys
import numpy as np
from align2 import emissions, force2, words, rms_frames, byte_range, SR, FPS, LEAD

def events(e, a):
    """[time, word] of everything read in this ayah, repeats included"""
    r = (e.get("r") or [None] * len(e["segs"]))[a - 1]
    return [list(v) for v in r] if r else [[t, k] for k, t in enumerate(e["w"][a - 1])]

def times(x, t0, t1, s, read, em=None):
    """-> [(ayah, word, start, end)], score, and the voice (loud or not) of every frame"""
    y = x[int(t0 * SR):int(t1 * SR)]; em = emissions(y) if em is None else em; W = [(a, k) for a, ks in read for k in ks]
    r = force2(em, 0, em.shape[0], [words(s, a)[k] for a, k in W])
    rms = rms_frames(y); thr = max(np.percentile(rms, 75) * .07, min(np.percentile(rms, 8) * 2.5, np.percentile(rms, 75) * .15))
    return [(a, k, t0 + p / FPS, t0 + q / FPS) for (a, k), p, q in zip(W, r[0], r[1])], r[2], rms >= thr

def flat(e, a):
    """the marked repeat of this ayah is not one; its cut is right"""
    R = [r or [] for r in e["r"]]; R[a - 1] = []
    if any(R): e["r"] = R
    else: e.pop("r", None)

def recut(e, s, t0, t1, read, x, idx=None, start=None, em=None):
    """read: [[ayah, [word, ...]], ...] in the order it is heard between t0 and t1. Changes e (one surah of data/<rec>.json) -> lines to print"""
    T, sc, V = times(x, t0, t1, s, read, em); start = start or {}; R = [r or [] for r in (e.get("r") or [[] for _ in e["segs"]])]; out = []
    # a word after a pause starts where the voice starts (a long vowel at the start is heard late by the model)
    S = []
    for i, (a, k, p, q) in enumerate(T):
        if str(a) in start and k == 0 and not any(t[0] == a for t in T[:i]): S.append(start[str(a)] - LEAD); continue
        lo = T[i - 1][3] if i else t0; f0, f = int((lo - t0) * FPS), int((p - t0) * FPS); g = f
        while g > f0 and V[g - 1]: g -= 1
        S.append(t0 + g / FPS if g > f0 + 5 and f - g < 4.5 * FPS and not V[max(f0, g - 8):g].any() else p)
    S = [t + LEAD for t in S]; old = {a: (list(e["segs"][a - 1]), events(e, a)) for a, _ in read}
    # the window opens just before a word whose time is known: that time, and the start of its ayah, stay
    known = next((v for v in old[read[0][0]][1] if v[0] >= t0 - .01), None); same = bool(known) and known[1] == T[0][1] and known[0] - t0 < .4 and str(read[0][0]) not in start
    if same: S[0] = known[0]
    for i in range(1, len(S)): S[i] = max(S[i], S[i - 1] + .02)
    for a, ks in read:
        ix = [i for i, t in enumerate(T) if t[0] == a]; N = len(e["w"][a - 1]); w, seg, was = list(e["w"][a - 1]), old[a][0][:], old[a][1]
        head = T[ix[0]][1] == 0 and not any(v[0] < t0 for v in was); tail = not any(v[0] >= t1 - .06 for v in was); seen = {}
        for i in ix: seen.setdefault(T[i][1], round(S[i], 2))
        ev = [[round(S[i], 2), T[i][1]] for i in ix]
        full = [v for v in was if v[0] < t0 and v[0] < ev[0][0] - .05] + ev + [v for v in was if v[0] >= t1 - .06 and v[0] > ev[-1][0] + .05]
        for k in range(N): w[k] = next((t for t, q in full if q == k), w[k])
        r = full if [k for _, k in full] != list(range(N)) else []
        if head and not (same and ix[0] == 0): seg[0] = round(max(t0, S[ix[0]] - .1), 2)
        if tail and not (ix[-1] + 1 == len(T) and was[-1][1] == T[-1][1] and S[ix[-1]] < seg[1] <= t1 + .01):      # its last word is the one it ended with: so is its end
            nx = S[ix[-1] + 1] - .1 if ix[-1] + 1 < len(T) else t1; g = min(len(V), int((nx - t0) * FPS)); g0 = int((T[ix[-1]][3] - t0) * FPS)
            while g > g0 and not V[g - 1]: g -= 1
            seg[1] = round(min(nx, t0 + g / FPS + .12), 2)
        e["segs"][a - 1], e["w"][a - 1], R[a - 1] = seg, w, r
        if idx and e.get("b"): e["b"][a - 1] = byte_range(*idx, seg)
        ks_ = " ".join(str(k) for _, k in r); out.append(f"{s}:{a} {old[a][0]} -> {seg}" + (f" read {ks_}" if r else ""))
    if any(R): e["r"] = R
    else: e.pop("r", None)
    return out

def problems(e):
    """cuts that overlap, and word times that run backwards or out of the cut"""
    S, bad = e["segs"], []
    for i, g in enumerate(S):
        if not g: continue
        p = S[i - 1] if i and (e.get("f") is None or e["f"][i] == e["f"][i - 1]) else None
        if p and g[0] < p[1] - .011: bad.append((i + 1, "overlap"))
        ev = events(e, i + 1)
        if any(ev[k][0] < ev[k - 1][0] for k in range(1, len(ev))) or ev[0][0] < g[0] - .02 or ev[-1][0] > g[1] + .02: bad.append((i + 1, "word times"))
    return bad
