"""Why would a browser lose time in an MP3? Prints, per file: tags, frame formats, junk between frames (with its
time position), the Info/Xing header's frame count against the real one, and what ffmpeg decodes.
  python3 scripts/mp3check.py <rec> <surahs>"""
import json, subprocess, sys, tempfile, urllib.request, collections
rec, surahs = sys.argv[1], [int(x) for x in sys.argv[2].split(",")]
BR1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
BR2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]
SRS = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000]}
def frame(d, p):
    if p + 4 > len(d): return None
    h = int.from_bytes(d[p:p + 4], "big")
    if (h >> 21) & 0x7FF != 0x7FF: return None
    ver, lay, bi, si = (h >> 19) & 3, (h >> 17) & 3, (h >> 12) & 15, (h >> 10) & 3
    if ver == 1 or lay != 1 or bi in (0, 15) or si == 3: return None
    sr = SRS[ver][si]; pad = (h >> 9) & 1; spf = 1152 if ver == 3 else 576
    br = (BR1 if ver == 3 else BR2)[bi]
    return (spf // 8 * br * 1000 // sr + pad), sr, br, spf, (h >> 6) & 3
for s in surahs:
    u = json.load(open(f"data/{rec}.json"))[str(s)]["u"]
    d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://tilawatalharamain.com/"}), timeout=600).read()
    print(f"\n== surah {s}: {u} ({len(d) / 1e6:.1f} MB)", flush=True)
    pos = 0
    if d[:3] == b"ID3":
        pos = 10 + ((d[6] & 127) << 21 | (d[7] & 127) << 14 | (d[8] & 127) << 7 | (d[9] & 127)) + (10 if d[5] & 16 else 0)
        print(f"ID3v2 tag at start: {pos} bytes", flush=True)
    fmts = collections.Counter(); junk = []; t = 0.0; n = 0; first = None; info = None
    while pos < len(d):
        f = frame(d, pos)
        if f and (pos + f[0] >= len(d) or frame(d, pos + f[0])):
            if first is None:
                first = pos; k = d[pos:pos + 200]
                for tag in (b"Xing", b"Info"):
                    i = k.find(tag)
                    if i >= 0 and k[i + 7] & 1: info = int.from_bytes(k[i + 8:i + 12], "big"); print(f"{tag.decode()} header: {info} frames", flush=True)
            fmts[f[1:]] += 1; n += 1; t += f[3] / f[1]; pos += f[0]
        else:
            q = pos
            while pos < len(d):
                g = frame(d, pos)
                if g and pos + g[0] < len(d) and frame(d, pos + g[0]): break
                pos += 1
            what = d[q:q + 4]
            junk.append((round(t, 2), pos - q, what))
    print(f"frames {n} (header says {info}), duration by frames {t:.2f}s; formats (sr, kbps, samples, mode): {dict(fmts)}", flush=True)
    big = [j for j in junk if j[1] > 0]
    print(f"junk between frames: {len(big)} places, {sum(j[1] for j in big)} bytes; first ones (time s, bytes, starts): {big[:12]}", flush=True)
    for k in range(len(d)):
        k = d.find(b"ID3", k + 1 if k else 1)
        if k < 0 or k > len(d) - 10: break
        if d[k + 3] in (2, 3, 4) and d[k + 4] == 0: print(f"   another ID3 tag at byte {k}", flush=True)
    with tempfile.NamedTemporaryFile(suffix=".mp3") as tf:
        tf.write(d); tf.flush()
        pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=codec_name,sample_rate,duration,start_time", "-of", "compact", tf.name], capture_output=True, text=True).stdout.strip()
        dec = subprocess.run(["ffmpeg", "-v", "error", "-i", tf.name, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
        print(f"ffprobe: {pr}\nffmpeg decodes {len(dec) / 32000:.2f}s", flush=True)
