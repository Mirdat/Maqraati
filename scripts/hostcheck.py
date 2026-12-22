"""One line per surah file of a mushaf that is spread over many hosts: final address, status, type, CORS, ranges, CBR/VBR.
  python3 scripts/hostcheck.py <rec>   (reads data/<rec>_src.json)"""
import collections, json, sys, urllib.request
BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; BR2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]
def info(d):
    p = 0
    if d[:3] == b"ID3": p = 10 + ((d[6] & 127) << 21 | (d[7] & 127) << 14 | (d[8] & 127) << 7 | (d[9] & 127))
    br = collections.Counter(); n = 0
    while p + 4 < len(d) and n < 4000:
        h = int.from_bytes(d[p:p + 4], "big"); v, l, b, r = (h >> 19) & 3, (h >> 17) & 3, (h >> 12) & 15, (h >> 10) & 3
        if (h >> 21) & 0x7FF != 0x7FF or v == 1 or l != 1 or b in (0, 15) or r == 3: p += 1; continue
        sr = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}[v][r]; k = (BR1 if v == 3 else BR2)[b]
        br[k] += 1; n += 1; p += (144 if v == 3 else 72) * k * 1000 // sr + ((h >> 9) & 1)
    return ("VBR" if len(br) > 1 else "CBR") + str(br.most_common(2)), [t.decode() for t in (b"Xing", b"Info", b"VBRI") if t in d[:200000]]
D = json.load(open(f"data/{sys.argv[1]}_src.json"))
for s in sorted(D, key=int):
    u = D[s]["u"]
    for ref in ("https://mirdat.github.io/", "https://tilawatalharamain.com/"):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Referer": ref, "Origin": "https://mirdat.github.io", "Range": "bytes=0-1500000"}), timeout=60)
            d = r.read(1500000); print(s, u[:70], "|", r.status, r.headers.get("Content-Type"), "CORS", r.headers.get("Access-Control-Allow-Origin"), r.headers.get("Content-Range"), info(d), "" if ref.startswith("https://mirdat") else "ONLY WITH THEIR REFERER", flush=True); break
        except Exception as e: print(s, u[:70], "| FAILED with", ref, e, flush=True)
