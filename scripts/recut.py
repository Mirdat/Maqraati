"""Cut chosen ayahs again after listening. scripts/recut.json is a list of
  {"rec", "s", "win": [t0, t1], "read": [[ayah, [word, word, ...]], ...]}   the words really read there, in order and with the repeats; word = its place in the ayah, from 0
     optional "start": {ayah: time} where its voice starts, when the model hears a long vowel late; "a": an ayah of the file, when a surah lies in several
  {"rec", "s", "a", "flat": 1}                                              the marked repeat is not one
Writes data/<rec>.json, with the byte ranges of the new cuts for the servers that allow them."""
import json, sys
sys.path.insert(0, "scripts")
only, sys.argv = sys.argv[1:], ["recut", "-"]      # align2 reads its mode from the command line
from align2 import get, decode, mp3_index
from edges import recut, flat, problems
last = [None, None, None]
jobs = [j for j in json.load(open("scripts/recut.json")) if not only or j["rec"] in only]
for rec in dict.fromkeys(j["rec"] for j in jobs):
    D = json.load(open(f"data/{rec}.json"))
    for j in (j for j in jobs if j["rec"] == rec):
        e = D[str(j["s"])]
        if j.get("flat"): flat(e, j["a"]); print(rec, f"{j['s']}:{j['a']} no repeat", flush=True); continue
        u = (e["fs"][e["f"][j.get("a", 1) - 1]] if "fs" in e else e)["u"]
        if last[0] != u: d = get(u); last[:] = [u, d, decode(d)]
        idx = (*mp3_index(last[1]), len(last[1])) if e.get("b") else None
        for l in recut(e, j["s"], *j["win"], j["read"], last[2], idx, j.get("start")): print(rec, l, flush=True)
        print(rec, j["s"], "problems:", problems(e), flush=True)
    json.dump(D, open(f"data/{rec}.json", "w"), ensure_ascii=False, separators=(",", ":"))
