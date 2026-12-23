"""Put the cuts found by edgecheck.py (parts/**/<rec>_<part>.json) into data/<rec>.json."""
import glob, json, re, sys
sys.path.insert(0, "scripts")
def problems(e):
    S, bad = e["segs"], []; R = e.get("r") or [None] * len(S)
    for i, g in enumerate(S):
        if not g: continue
        p = S[i - 1] if i and (e.get("f") is None or e["f"][i] == e["f"][i - 1]) else None
        if p and g[0] < p[1] - .011: bad.append((i + 1, "overlap"))
        ev = R[i] or [[t, k] for k, t in enumerate(e["w"][i])]
        if any(ev[k][0] < ev[k - 1][0] for k in range(1, len(ev))) or ev[0][0] < g[0] - .02 or ev[-1][0] > g[1] + .02: bad.append((i + 1, "word times"))
    return bad
F = {}
for f in glob.glob("parts/**/*.json", recursive=True): F.setdefault(re.sub(r"_\d+\.json$", "", f.split("/")[-1]), []).append(f)
for rec, fs in sorted(F.items()):
    D = json.load(open(f"data/{rec}.json")); n = 0; bad = []
    for f in fs:
        for s, ay in json.load(open(f)).items():
            e = D[s]; R = [r or [] for r in (e.get("r") or [[] for _ in e["segs"]])]; before = problems(e)
            for a, c in ay.items():
                i = int(a) - 1; e["segs"][i], e["w"][i], R[i] = c["seg"], c["w"], c["r"]; n += 1
                if "b" in c: e["b"][i] = c["b"]
            if any(R): e["r"] = R
            else: e.pop("r", None)
            bad += [(s, *p) for p in problems(e) if p not in before]
    print(rec, "ayahs changed:", n, "| new problems:", bad)
    if n: json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
