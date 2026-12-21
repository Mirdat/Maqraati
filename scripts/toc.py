"""Chrome seeks in a VBR MP3 with the file's Xing table of contents (FFmpeg fast seek): it jumps to TOC entry i
(the largest i with i*D <= T, D = duration/100), restarts its clock at i*D and plays from the first frame after the
entry's byte offset. So after a seek to T the sound is really at T + e[i], where e[i] = (time of that frame) - i*D:
off by up to ~9 s in these files (measured with real Chrome, scripts/seekcheck.py). This writes e (and D) into
data/<rec>.json, so the app can seek to the right place and keep the highlight in step.
  python3 scripts/toc.py <rec> [surahs]"""
import json, sys, urllib.request, time
import numpy as np
sys.path.insert(0, "scripts")
rec = sys.argv[1]; path = f"data/{rec}.json"; D = json.load(open(path))
surahs = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 and sys.argv[2] else sorted(int(s) for s in D)
BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; SRS = [44100, 48000, 32000]

def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://tilawatalharamain.com/"}), timeout=600).read()
        except Exception as e:
            print("  retry", e, flush=True); time.sleep(10 * (k + 1))
    raise RuntimeError("download failed")

def toc_offsets(d):
    pos = 0
    if d[:3] == b"ID3": pos = 10 + ((d[6] & 127) << 21 | (d[7] & 127) << 14 | (d[8] & 127) << 7 | (d[9] & 127)) + (10 if d[5] & 16 else 0)
    def hdr(p):
        if p + 4 > len(d): return None
        h = int.from_bytes(d[p:p + 4], "big")
        if (h >> 21) & 0x7FF != 0x7FF or (h >> 19) & 3 != 3 or (h >> 17) & 3 != 1: return None
        bi, si = (h >> 12) & 15, (h >> 10) & 3
        if bi in (0, 15) or si == 3: return None
        return 144 * BR1[bi] * 1000 // SRS[si] + ((h >> 9) & 1), SRS[si]
    offs = []; sr = 44100
    while pos < len(d):
        r = hdr(pos)
        if r and (pos + r[0] >= len(d) or hdr(pos + r[0])): offs.append(pos); sr = r[1]; pos += r[0]
        else: pos += 1
        if len(offs) == 2 and b"Xing" not in d[offs[0]:offs[0] + 200]: return None, "no Xing TOC (CBR or none)"
    x = offs[0]; k = d[x:x + 200]; i = k.find(b"Xing")
    flags = int.from_bytes(k[i + 4:i + 8], "big"); p = i + 8; nfr = nby = toc = None
    if flags & 1: nfr = int.from_bytes(k[p:p + 4], "big"); p += 4
    if flags & 2: nby = int.from_bytes(k[p:p + 4], "big"); p += 4
    if flags & 4: toc = list(k[p:p + 100])
    if not toc or not nfr: return None, "Xing without TOC"
    base = offs[1]; size = nby or (len(d) - base); dur = nfr * 1152 / sr; audio = offs[1:]
    e = [round(int(np.searchsorted(audio, toc[j] * size // 256 + base)) * 1152 / sr - j * dur / 100, 3) for j in range(100)]
    e = [e[0]] + [round(x - 0.04, 3) for x in e[1:]]   # measured in Chrome: it lands ~40 ms before this model's frame
    return (e, round(dur / 100, 5)), "TOC"

for s in surahs:
    ent = D[str(s)]
    if ent.get("b"): continue                 # played from byte ranges, no seeking in the whole file
    u = ent["u"]
    if not u.lower().endswith(".mp3"): print(s, "not mp3, skipped", flush=True); continue
    d = get(u)
    if d[4:8] == b"ftyp": print(s, "mp4 inside, skipped", flush=True); continue
    r, why = toc_offsets(d)
    if not r: ent.pop("toc", None); ent.pop("td", None); print(s, why, flush=True); continue
    e, td = r; ent["toc"] = e; ent["td"] = td
    print(s, f"TOC: Chrome lands off by {min(e):+.2f}..{max(e):+.2f}s", flush=True)
json.dump(D, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
