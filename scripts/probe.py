"""Look at the files of one-file-per-surah recordings before aligning them: there or not, size, length, how encoded, CORS, byte ranges.
  python3 scripts/probe.py name=https://host/path/{sss}.mp3 ..."""
import json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.argv, args = [sys.argv[0], ""], sys.argv[1:]
src = open("scripts/hostcheck.py").read().split("D = json.load")[0]; exec(src)
Q = json.load(open("data/qpc_words.json")); LET = [sum(1 for a in s for w in a for c in w if "\u0621" <= c <= "\u064A") for s in Q]
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/"}
def one(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(UA, Range="bytes=0-600000")), timeout=60); d = r.read(600001)
        cr = r.headers.get("Content-Range") or ""; size = int(cr.split("/")[-1]) if "/" in cr else int(r.headers.get("Content-Length") or 0)
        i = info(d); br = int(i[0].split("(")[1].split(",")[0]) if "(" in i[0] else 0
        return dict(st=r.status, size=size, cors=r.headers.get("Access-Control-Allow-Origin"), url=r.geturl(), info=str(i), sec=size * 8 / 1000 / br if br else 0, type=r.headers.get("Content-Type"))
    except Exception as e: return dict(err=str(e)[:80])
for a in args:
    name, pat = a.split("=", 1); 
    with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, [pat.replace("{sss}", f"{s:03d}") for s in range(1, 115)]))
    ok = [r for r in R if "err" not in r]; print(f"\n=== {name}: {len(ok)} of 114 files; {sum(r['size'] for r in ok) / 1e9:.2f} GB, about {sum(r['sec'] for r in ok) / 3600:.1f} h; CORS {sorted({str(r['cors']) for r in ok})}; {sorted({r['info'] for r in ok})[:12]}")
    print("missing:", [(s + 1, r["err"]) for s, r in enumerate(R) if "err" in r][:20]); print("example:", ok[0] if ok else None)
    p = sorted(r["sec"] / LET[s] for s, r in enumerate(R) if r.get("sec") and LET[s] > 300); med = p[len(p) // 2] if p else 1
    print(f"pace {med:.3f} s per letter; odd:", [(s + 1, round(r["sec"]), round(r["sec"] / LET[s] / med, 2)) for s, r in enumerate(R) if r.get("sec") and not .75 < (r["sec"] - 6) / LET[s] / med < 1.35 and LET[s] > 300], flush=True)
try:
    j = json.load(urllib.request.urlopen(urllib.request.Request("https://mp3quran.net/api/v3/ayat_timing/reads", headers=UA), timeout=60)); print("\nayah timings offered:", [(x["id"], x["name"], x.get("folder_url")) for x in j if any(k in x["name"] for k in ("شاهين", "طبلا"))])
    j = json.load(urllib.request.urlopen(urllib.request.Request("https://mp3quran.net/api/v3/reciters?language=ar", headers=UA), timeout=60)); print("mp3quran:", [(x["name"], [(m["name"], m["server"], m["surah_total"]) for m in x["moshaf"]]) for x in j["reciters"] if any(k in x["name"] for k in ("شاهين", "طبلا"))])
except Exception as e: print("mp3quran api", e)
