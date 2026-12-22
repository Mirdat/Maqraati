"""Join the juz parts (align2.py juz) into data/<rec>.json: per surah, "fs" = the files its ayahs are in, "f" = which file each ayah is in."""
import glob, json, re, sys
rec = sys.argv[1]; QPC = json.load(open("data/qpc_words.json")); J = json.load(open("quran.json"))["j"]; by = {}
for f in glob.glob(f"parts/**/{rec}__*.json", recursive=True): by.update(json.load(open(f)))
for e in by.values(): e["u"] = re.sub(r"https://ia\d+\.us\.archive\.org/\d+/items/", "https://archive.org/download/", e["u"])   # the address that lasts
print("juz here:", sorted(map(int, by)), "missing:", [j for j in range(1, 31) if str(j) not in by])
letters = lambda s, a: max(1, sum(1 for w in QPC[s - 1][a - 1] for c in w if "\u0621" <= c <= "\u064A"))
D, twice, odd = {}, [], []
for s in range(1, 115):
    n = len(QPC[s - 1]); segs, wt, rp, fi = [None] * n, [None] * n, [None] * n, [None] * n; fs = []; qs = []
    for j in sorted(by, key=int):
        p = by[j]["p"].get(str(s))
        if not p: continue
        k = len(fs); fs.append({x: by[j][x] for x in ("u", "dur", "sz", "toc", "td") if x in by[j]}); a1 = p["a"][0]; qs.append((p["q"], len(p["segs"])))
        for i, g in enumerate(p["segs"]):
            a = a1 + i
            if g is None: continue
            if segs[a - 1] is not None:
                twice.append((s, a, int(j)))
                if J[s - 1][a - 1] != int(j): continue
            segs[a - 1], wt[a - 1], fi[a - 1] = g, p["w"][i], k; rp[a - 1] = (p.get("r") or [[]] * (i + 1))[i]
            pace = (g[1] - g[0]) / letters(s, a)
            if not .06 < pace < 1.5: odd.append((s, a, round(pace, 2)))
    if not fs: continue
    D[str(s)] = {"fs": fs, "f": fi, "segs": segs, "w": wt, "q": round(sum(q * m for q, m in qs) / sum(m for _, m in qs), 3), "dur": round(sum(g[1] - g[0] for g in segs if g), 1)}
    if any(rp): D[str(s)]["r"] = [r or [] for r in rp]
miss = [(s, a) for s in range(1, 115) for a in range(1, len(QPC[s - 1]) + 1) if str(s) not in D or D[str(s)]["segs"][a - 1] is None]
print(rec, "surahs", len(D), "ayahs", sum(1 for e in D.values() for g in e["segs"] if g), "missing", len(miss), miss[:40], "| in two files:", len(twice), twice[:20], "| odd length:", odd[:30])
print("lowest quality", sorted((e["q"], int(s)) for s, e in D.items())[:12], "| VBR files", sum(1 for e in by.values() if "toc" in e))
json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
