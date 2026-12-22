"""File size of every surah file (bytes), so the app can say how much a download takes: adds "sz" to data/<rec>.json.
A server that will not answer from here gets an estimate from the length (160 kbps)."""
import concurrent.futures as cf, glob, json, os, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Referer": "https://tilawatalharamain.com/", "Range": "bytes=0-1"}
def size(u):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                m = re.search(r"/(\d+)$", r.headers.get("Content-Range") or ""); ct = r.headers.get("Content-Type") or ""
                if "html" in ct: return None
                return int(m[1]) if m else int(r.headers["Content-Length"])
        except Exception: pass
for p in sorted(glob.glob("data/*.json")):
    d = json.load(open(p))
    if not isinstance(d, dict) or "1" not in d or not isinstance(d["1"], dict) or "u" not in d["1"]: continue
    todo = [s for s in d if "sz" not in d[s] or d[s].get("sze")]
    with cf.ThreadPoolExecutor(6) as ex: got = dict(zip(todo, ex.map(lambda s: size(d[s]["u"]), todo)))
    est = 0
    for s, n in got.items():
        if n: d[s]["sz"] = n; d[s].pop("sze", None)
        else: d[s]["sz"] = int(d[s].get("dur", 60) * 20000); d[s]["sze"] = 1; est += 1
    json.dump(d, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
    print(os.path.basename(p), len(d), "surahs", round(sum(e["sz"] for e in d.values()) / 1e6), "MB; estimated", est, flush=True)
