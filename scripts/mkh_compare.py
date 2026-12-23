"""Our cuts of the English Mukhtasar next to the verse times on the publisher's video pages (72 surahs; the videos have a shorter opening and
slightly shorter pauses, so the length of each verse is compared, not its time).  mkh_compare.py [data file]"""
import json, re, sys, urllib.request
import numpy as np
from concurrent.futures import ThreadPoolExecutor
D = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/mukhtasar_en.json"))
def page(s):
    for k in range(3):
        try: return s, urllib.request.urlopen(urllib.request.Request(f"https://mokhtasrmedia.com/english/{s:03d}/", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404: return s, ""
        except Exception: pass
    return s, ""
with ThreadPoolExecutor(6) as ex: P = dict(ex.map(page, range(1, 115)))
n = 0; dif = []; far = []
for s, t in P.items():
    V = []
    for sec, name in re.findall(r'data-s="(\d+)"><b>[\d:]+</b><span[^>]*>([^<]+)<', t):
        m = re.match(r"\s*(?:Verses?|Ayahs?)\s+(\d+)(?:\D+(\d+))?", name)
        if m: V.append((int(m[1]), int(m[2] or m[1]), int(sec)))
    if len(V) < 2 or str(s) not in D: continue
    n += 1; g = D[str(s)]["segs"]; row = []
    for (a, b, t0), (a2, _, t1) in zip(V, V[1:]):
        if a2 - 1 >= len(g) or not g[a - 1] or not g[a2 - 1]: continue
        d = (g[a2 - 1][0] - g[a - 1][0]) - (t1 - t0); dif.append(d); row.append(d)
        if abs(d) > 3.5: far.append((s, a, a2, round(d, 1)))
print(f"{n} surahs, {len(dif)} verses compared: length differs by median {np.median(dif):+.2f} s, 90 % within {np.percentile(np.abs(dif), 90):.2f} s, 99 % within {np.percentile(np.abs(dif), 99):.2f} s; more than 3.5 s: {len(far)}")
print("FAR (surah, verse, next, seconds longer here):", far[:150])
