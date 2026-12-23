"""Set the cuts of chosen ayahs by hand, after listening. Reads scripts/recut.json: {rec: {surah: {ayah: {"seg": [start, end], "w": [...], "r": [[t, word], ...]}}}}
and writes data/<rec>.json, with the byte ranges of the new cuts for the servers that allow them."""
import json, sys
sys.path.insert(0, "scripts")
from align2 import get, mp3_index, byte_range
for rec, S in json.load(open("scripts/recut.json")).items():
    if len(sys.argv) > 1 and rec not in sys.argv[1:]: continue
    D = json.load(open(f"data/{rec}.json"))
    for s, ay in S.items():
        e = D[s]; idx = None
        if e.get("b"):
            data = get(e["u"]); offs, sr = mp3_index(data); idx = (offs, sr, len(data))
        r = e.get("r") or [[] for _ in e["segs"]]
        for a, c in ay.items():
            i = int(a) - 1; old = e["segs"][i]
            e["segs"][i] = c["seg"]
            if "w" in c: e["w"][i] = c["w"]
            if "r" in c: r[i] = c["r"]
            if idx: e["b"][i] = byte_range(*idx, c["seg"])
            print(rec, s, a, old, "->", c["seg"], e["b"][i] if idx else "", "words", len(e["w"][i]), "repeats", len(r[i]))
        if any(r): e["r"] = r
        else: e.pop("r", None)
        bad = [k + 1 for k in range(1, len(e["segs"])) if e["segs"][k] and e["segs"][k - 1] and e["segs"][k][0] < e["segs"][k - 1][1] - .011]
        print(rec, s, "cuts that overlap:", bad)
    json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
