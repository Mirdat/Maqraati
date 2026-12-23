"""Put the repairs found by align2.py check (parts/**/<rec>__fix_*.json) into data/<rec>.json."""
import glob, json, sys
rec = sys.argv[1]; D = json.load(open(f"data/{rec}.json")); n = 0
for f in glob.glob(f"parts/**/{rec}__fix_*.json", recursive=True):
    for s, ay in json.load(open(f)).items():
        e = D[s]; N = len(e["segs"]); r = e.get("r") or [[] for _ in range(N)]
        for a, (g, w, ev, *br) in ay.items():
            a = int(a) - 1; e["segs"][a], e["w"][a], r[a] = g, w, ev; n += 1
            if e.get("b"):
                if not br: raise SystemExit("this mushaf has byte ranges: the check must give them too")
                e["b"][a] = br[0]
        if any(r): e["r"] = r
        else: e.pop("r", None)
if rec == "yasser_juz": D["38"]["segs"][66] = D["38"]["w"][66] = None   # 38:67 is not in the recording (the sound jumps from 38:66 to 38:68)
bad = [(s, a + 1) for s, e in D.items() for a in range(1, len(e["segs"])) if e["segs"][a] and e["segs"][a - 1] and (e.get("f") is None or e["f"][a] == e["f"][a - 1]) and e["segs"][a][0] < e["segs"][a - 1][1] - .011]
print(rec, "ayahs repaired:", n, "| cuts that overlap:", bad[:20])
json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
