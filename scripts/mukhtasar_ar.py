"""Al-Mukhtasar in Arabic, 7th edition, read aloud (Dar Al-Mukhtasar's own podcast, one episode per surah): the surah's name and aim, then every
ayah (or a few together) is recited and its explanation read. The words of both are known, so both are laid on the sound together.
  mukhtasar_ar.py hear <surahs>          letter probabilities and loudness of the episodes -> em/<s>.npz
  mukhtasar_ar.py place <tag> <surahs>   where each ayah, each explanation and each word is -> data/parts/mukhtasar_ar__<tag>.json, with a report
  mukhtasar_ar.py merge                  the parts -> data/mukhtasar_ar.json, data/cap/mukhtasar_ar/"""
import glob, json, os, re, sys, time, urllib.request
mode, args, sys.argv = sys.argv[1], sys.argv[2:], ["mukhtasar_ar", "-"]
import numpy as np
FEED = "https://anchor.fm/s/fbad4c00/podcast/rss"; SR, FPS = 16000, 50.0

def episodes():
    t = urllib.request.urlopen(urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read().decode("utf-8", "replace"); E = {}
    for q in re.findall(r"<item>(.*?)</item>", t, re.S):
        n = re.search(r"\b(\d{3})\b", re.search(r"<title>(.*?)</title>", q, re.S)[1]); u = re.search(r'<enclosure[^>]*url="([^"]+)"', q)
        if n and u: E[int(n[1])] = u[1].replace("&amp;", "&")
    return E

if mode == "hear":
    sys.path.insert(0, "scripts"); from align2 import get, decode, emissions, rms_frames, mp3_index
    E = episodes(); os.makedirs("em", exist_ok=True); bad = []
    for s in map(int, args[0].split(",")):
        try:
            t0 = time.time(); b = get(E[s]); x = decode(b); offs, sr = mp3_index(b); sizes = np.diff(offs); n = len(offs); t1 = time.time()
            hdr = int.from_bytes(b[offs[0]:offs[0] + 4], "big"); v1 = hdr >> 19 & 3 == 3; spf = 1152 if v1 else 576; dur = n * spf / sr
            kbps = ([0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320] if v1 else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160])[hdr >> 12 & 15]
            tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI", b"LAME") if t in b[max(0, offs[0] - 1500):offs[0] + 400]]
            k = kbps * 125 / ((offs[-1] - offs[0]) / ((n - 1) * spf / sr))            # Chrome counts bytes at the rate named in the first frame
            u, c = np.unique(sizes, return_counts=True); info = {"u": E[s], "sz": len(b), "frames": n, "sr": sr, "dur": round(dur, 2), "first": int(offs[0]), "sizes": [[int(p), int(q)] for p, q in sorted(zip(u, c), key=lambda v: -v[1])[:4]], "kbps": kbps, "k": round(k, 6), "tag": tag}
            # how far a place counted that way is from the true one, over the file
            true = np.arange(n) * spf / sr; there = (np.array(offs) - offs[0]) / (kbps * 125); info["off"] = [round(float((there - true)[int(q * (n - 1))]), 2) for q in (.1, .25, .5, .75, 1)]
            em = emissions(x); os.makedirs("em", exist_ok=True); np.savez(f"em/{s}.npz", em=np.maximum(em.numpy(), -30).round(2).astype(np.float16), rms=rms_frames(x).astype(np.float32), info=json.dumps(info))
            print(s, info, "decoded", round(len(x) / SR, 2), f"{t1 - t0:.0f}s + {time.time() - t1:.0f}s", flush=True)
        except Exception as ex: bad.append(s); print(s, "FAILED", repr(ex)[:300], flush=True)
    if bad: raise SystemExit(f"failed: {bad}")
