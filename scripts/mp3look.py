"""How an mp3 file is made: runs of frames with the same header, places between frames that are no frames, length by ffprobe.   python3 scripts/mp3look.py <url> ..."""
import subprocess, sys, urllib.request, collections
BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]; BR2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0]
for u in sys.argv[1:]:
    d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read(); p = 0; runs = []; junk = []; j0 = None; t = 0
    if d[:3] == b"ID3": p = 10 + ((d[6] & 127) << 21 | (d[7] & 127) << 14 | (d[8] & 127) << 7 | (d[9] & 127))
    start = p
    while p + 4 < len(d):
        h = int.from_bytes(d[p:p + 4], "big"); v, l, b, r = (h >> 19) & 3, (h >> 17) & 3, (h >> 12) & 15, (h >> 10) & 3
        if (h >> 21) != 0x7FF or v == 1 or l != 1 or b in (0, 15) or r == 3:
            if j0 is None: j0 = p
            p += 1; continue
        if j0 is not None: junk.append((j0, p - j0, round(t, 2), d[j0:j0 + 12])); j0 = None
        sr = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}[v][r]; k = (BR1 if v == 3 else BR2)[b]; spf = 1152 if v == 3 else 576; n = (144 if v == 3 else 72) * k * 1000 // sr + ((h >> 9) & 1); key = (v, sr, "mono" if (h >> 6) & 3 == 3 else "stereo")
        if runs and runs[-1][0] == key: runs[-1][1] += 1; runs[-1][2][k] += 1
        else: runs.append([key, 1, collections.Counter({k: 1}), round(t, 2)])
        t += spf / sr; p += n
    open("/tmp/x.mp3", "wb").write(d); pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=sample_rate,channels", "-of", "csv=p=0", "/tmp/x.mp3"], capture_output=True, text=True).stdout.split() if __import__("shutil").which("ffprobe") else None
    print("LK", u, len(d), "first frame at", start, "| length by frames", round(t, 2), "| ffprobe", pr); print("LK   runs", [(k, n, dict(c.most_common(3)), t0) for k, n, c, t0 in runs[:12]], len(runs)); print("LK   junk", junk[:12], len(junk))
