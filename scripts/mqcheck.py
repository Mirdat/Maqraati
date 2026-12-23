"""Compare the ayah starts of data/<rec>.json with mp3quran's own ayah timings of the same files: every start that differs by more than 1.5 s.
  python3 scripts/mqcheck.py <rec> <read id>"""
import json, sys, time, urllib.request
rec, read = sys.argv[1:3]; D = json.load(open(f"data/{rec}.json")); n = 0; far = []; miss = []; dif = []
for s in range(1, 115):
    for k in range(4):
        try: j = json.load(urllib.request.urlopen(urllib.request.Request(f"https://mp3quran.net/api/v3/ayat_timing?surah={s}&read={read}", headers={"User-Agent": "Mozilla/5.0"}), timeout=60)); break
        except Exception as e: j = None; time.sleep(3 * (k + 1))
    e = D.get(str(s))
    if not j or not e: miss.append(s); continue
    m = {x["ayah"]: (x["start_time"] / 1000, x["end_time"] / 1000) for x in j}
    for a, g in enumerate(e["segs"], 1):
        if not g or a not in m or a == 1: continue
        n += 1; d = g[0] - m[a][0]; dif.append(d)
        if abs(d) > 1.5: far.append((f"{s}:{a}", round(g[0], 1), round(m[a][0], 1), round(d, 1), "r" if (e.get("r") or [[]] * 300)[a - 1] or (a > 1 and (e.get("r") or [[]] * 300)[a - 2]) else ""))
dif.sort(); print(rec, "ayah starts compared", n, "median difference", round(dif[len(dif) // 2], 2) if dif else None, "| more than 1.5 s apart:", len(far), "| no timings:", miss)
for i in range(0, len(far), 6): print("  ", far[i:i + 6])
