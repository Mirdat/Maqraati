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

def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://tilawatalharamain.com/"}), timeout=600).read()
        except Exception as e:
            print("  retry", e, flush=True); time.sleep(10 * (k + 1))
    raise RuntimeError("download failed")

from mp3toc import toc_offsets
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
