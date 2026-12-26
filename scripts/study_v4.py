#!/usr/bin/env python3
"""data/st/v4.json: which signs of the coloured page fonts (KFGQPC QCF4 COLOR, one font a page, served by Quran.com) make up
each word of the app's own pages (mushaf.json), so that a page can be shown in the colours of the tajweed mushaf.

  per page: how many signs, from U+FC41 on, each glyph of mushaf.json has here; 0: the font has none, the app's own is kept; x: it is part of the sign before
usage: study_v4.py v4.json.gz   ({page: [[line, "s:a", "w" or "e", signs], …]}, the words of api.quran.com/api/v4/verses/by_page with code_v2)
"""
import json, gzip, sys, re, collections
V = json.load(gzip.open(sys.argv[1])); M = json.load(open("mushaf.json")); T = json.load(open("quran.json"))["t"]
K = [None] + [(s, a) for s in range(1, 115) for a in range(1, len(T[s - 1]) + 1)]
QUARTER = set(map(int, re.search(r"const QUARTER=new Set\(\[([^\]]*)\]", open("index.html", encoding="utf8").read()).group(1).split(",")))
W = collections.defaultdict(list); fp = 0; ALL = collections.defaultdict(str)      # ayah -> [(kind, page of the font, signs), …] in order
for p in range(1, 605):
    for _, k, t, c in V[str(p)]:
        if c[0] == "\ufc41": fp += 1                       # each font begins with this sign; the pages of the answer are those of another print
        W[k].append((t, fp, c)); ALL[fp] += c.replace(" ", "")
assert fp == 604
cnt = collections.Counter()
for pg in M:
    for ln in pg["l"]:
        for g, c in ln.get("r", []): cnt[g] += c
glyphs = {}; odd = []
for g in range(1, len(K)):
    s, a = K[g]; it = W[f"{s}:{a}"]; q = g in QUARTER; n = cnt[g]; out = []
    words = [x for x in it if x[0] == "w"]; end = [x for x in it if x[0] != "w"][0]
    for i, (_, p, c) in enumerate(words):
        c = c.replace(" ", "")
        if q and i == 0:      # the sign of the quarter stands before the first word, or this font has none here
            if len(c) > 1: out += [(p, c[0]), (p, c[1:])]
            else: out += [(p, ""), (p, c)]; odd.append((s, a, "no quarter sign"))
        else: out.append((p, c))
    if "\u06e9" in T[s - 1][a - 1]:
        p, c = out.pop(); out += [(p, c[:-1]), (p, c[-1])]
    out.append((end[1], end[2]))
    if len(out) != n:
        if (s, a) == (37, 130): out[2:3] = [(out[2][0], out[2][1][0]), (out[2][0], out[2][1][1])]; glyphs[g] = out; continue      # "il yasin" is one word there
        w = T[s - 1][a - 1].split(); odd.append((s, a, len(out), n))
        j = [i for i, x in enumerate(w) if x == "بَعۡدَ" and w[i + 1] == "مَا"]
        i = j[0] + q; out.insert(i + 1, (out[i][0], None))      # "ba'da ma" is one sign there
    assert len(out) == n, (s, a, len(out), n, [(p, c.encode("unicode_escape")) for p, c in out])
    glyphs[g] = out
res = []; used = collections.defaultdict(str); at = collections.Counter()
for pg in M:
    runs = []
    for ln in pg["l"]:
        for g, c in ln.get("r", []):
            for x in glyphs[g][at[g]:at[g] + c]:
                p, s = x; one = "x" if s is None else str(len(s)); s = s or ""; used[p] += s
                if not runs or runs[-1][0] != p and s: runs.append([p, ord(s[0]) if s else 0, ""])
                if s and not runs[-1][1]: runs[-1][1] = ord(s[0])
                runs[-1][2] += one
            at[g] += c
    res.append(runs)
for p in range(1, 605):
    want = ALL[p]
    assert used[p] == want, p; assert all(ord(b) == ord(a) + 1 for a, b in zip(want, want[1:])), p
assert all(len(r) == 1 and r[0][0] == p and r[0][1] == 0xfc41 for p, r in enumerate(res, 1))      # the prints agree: one font for each page of the app, from its first sign on
json.dump([r[0][2] for r in res], open("data/st/v4.json", "w"), separators=(",", ":"))
import os; print("pages", len(res), os.path.getsize("data/st/v4.json") // 1024, "KB"); print(odd)
