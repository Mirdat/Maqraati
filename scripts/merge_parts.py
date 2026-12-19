import json, glob, os, collections
by = collections.defaultdict(dict)
for f in glob.glob("parts/**/*.json", recursive=True):
    rec = os.path.basename(f).split("__")[0]
    by[rec].update(json.load(open(f)))
for rec, d in by.items():
    p = f"data/{rec}.json"
    base = json.load(open(p)) if os.path.exists(p) else {}
    base.update(d)
    json.dump(base, open(p, "w"), separators=(",", ":"))
    print(rec, "merged", len(d), "total", len(base), "low scores", sorted((v["score"], int(s)) for s, v in base.items() if v.get("score", 1) < .8))
