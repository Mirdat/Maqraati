"""merge aligner parts: surah mode -> data/<rec>.json, ayah mode -> data/w/<rec>.json"""
import collections, glob, json, os, sys
mode = sys.argv[1]; by = collections.defaultdict(dict)
for f in glob.glob("parts/**/*.json", recursive=True):
    by[os.path.basename(f).split("__")[0]].update(json.load(open(f)))
os.makedirs("data/w", exist_ok=True)
for rec, d in sorted(by.items()):
    p = f"data/{rec}.json" if mode == "surah" else f"data/w/{rec}.json"
    base = json.load(open(p)) if os.path.exists(p) else {}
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
