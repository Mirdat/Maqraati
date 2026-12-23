"""Puts one surah of an aligner part into data/<rec>.json, for a file that merge2.py turned down although it is right
(Rajih, Khallad 'an Hamzah, 48: the file opens with the end of surah 47, joined to it without a basmala).  put_surah.py <rec> <surah> <folder of the part>"""
import glob, json, sys
rec, s, d = sys.argv[1:4]; D = json.load(open(f"data/{rec}.json"))
for f in glob.glob(f"{d}/**/{rec}__*.json", recursive=True):
    P = json.load(open(f))
    if s in P: e = P[s]; e.pop("score", None); D[s] = e; print("put", rec, s, "from", f, "first ayah", e["segs"][0], "of", e.get("dur"))
json.dump({k: D[k] for k in sorted(D, key=int)}, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":")); assert s in D
