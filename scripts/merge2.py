"""merge aligner parts: surah mode -> data/<rec>.json, ayah mode -> data/w/<rec>.json"""
import collections, glob, json, os, sys
mode = sys.argv[1]; by = collections.defaultdict(dict)
QPC = json.load(open("data/qpc_words.json"))
def letters(s, a): return max(1, sum(1 for w in QPC[s - 1][a - 1] for c in w if "\u0621" <= c <= "\u064A"))
def check(s, e):
    """plausibility of one surah's ayah timings: starts near the start, covers the recording, steady pace"""
    allsegs = e.get("segs") or []; dur = e.get("dur") or (allsegs[-1][1] if allsegs else 0)
    if len(allsegs) != len(QPC[s - 1]) or not dur: return False, "count/duration"
    idx = [i for i, g in enumerate(allsegs) if g]; segs = [allsegs[i] for i in idx]   # None: ayah not in the recording
    if not segs: return False, "no ayahs"
    if any(b[0] < a[0] for a, b in zip(segs, segs[1:])): return False, "order"
    pc = e.get("pc")   # the file holds only parts of the surah: [[start, end], ...] of each part, in seconds
    if pc:
        span = sum(b - a for a, b in pc)
        if segs[0][0] > pc[0][0] + 60: return False, f"first ayah starts at {segs[0][0]:.0f}s, its part at {pc[0][0]:.0f}s"
        if sum(b - a for a, b in segs) < .5 * (span - (segs[0][0] - pc[0][0])): return False, "ayahs cover too little of the parts"
        if segs[-1][1] < pc[-1][1] - max(60.0, .4 * (pc[-1][1] - pc[-1][0])): return False, "last ayah ends too early"
    else:
        if segs[0][0] > min(60.0, max(30.0, .1 * dur)): return False, f"ayah 1 starts at {segs[0][0]:.0f}s of {dur:.0f}s"
        if sum(b - a for a, b in segs) < .5 * (dur - segs[0][0]): return False, "ayahs cover too little of the recording"   # after the opening (isti'adha, basmala)
        if segs[-1][1] < .6 * dur: return False, f"last ayah ends at {segs[-1][1]:.0f}s of {dur:.0f}s"
    r = sorted((g[1] - g[0]) / letters(s, i + 1) for i, g in zip(idx, segs)); med = r[len(r) // 2]
    if not .06 <= med <= 1.2: return False, f"pace {med:.2f}s/letter"
    odd = sum(1 for x in r if x < med / 4 or x > med * 4)
    if len(segs) >= 6 and odd > .12 * len(segs): return False, f"{odd} ayahs with odd length"
    return True, ""
for f in glob.glob("parts/**/*.json", recursive=True):
    by[os.path.basename(f).split("__")[0]].update(json.load(open(f)))
os.makedirs("data/w", exist_ok=True)
for rec, d in sorted(by.items()):
    p = f"data/{rec}.json" if mode == "surah" else f"data/w/{rec}.json"
    base = json.load(open(p)) if os.path.exists(p) else {}
    if mode == "surah":
        rejected = []
        for s_, e in list(d.items()):
            ok, why = check(int(s_), e)
            if not ok: rejected.append((int(s_), why)); d.pop(s_)
        if rejected: print(rec, "REJECTED (previous timings kept):", sorted(rejected))
    base.update(d)
    if mode == "surah":
        for e in base.values(): e.pop("score", None)
    json.dump(base, open(p, "w"), separators=(",", ":"))
    if mode == "surah":
        low = sorted((v.get("q", 1), int(s)) for s, v in d.items())[:6]
        print(rec, "new", len(d), "total", len(base), "lowest quality surahs", low)
    else:
        n = sum(1 for row in base.values() for w in row if w); tot = sum(len(row) for row in base.values())
        print(rec, "ayahs with word times", n, "of", tot)
