"""The words on the screen in the publisher's English videos of Al-Mukhtasar (72 surahs): the same words that are read in the recordings.
cap_ocr.py <surah,surah,...>  ->  cap/ocr_<s>.json: [[from, till, text], ...] in the time of the video"""
import json, os, re, subprocess, sys, time, urllib.request
import numpy as np, cv2
H = {"User-Agent": "Mozilla/5.0"}; FPS = 2; X, Y, W, HH = 108, 240, 884, 350; os.makedirs("cap", exist_ok=True)
TESS = ["--oem", "1", "--psm", "6", "-l", "eng", "-c", "preserve_interword_spaces=0"] + (["--tessdata-dir", "/tmp/tess"] if os.path.exists("/tmp/tess/eng.traineddata") else [])
def ocr(g):
    """g: the white of the picture, 0..255"""
    ys, xs = np.nonzero(g > 120); a, b, c, d = max(0, ys.min() - 8), ys.max() + 9, max(0, xs.min() - 12), xs.max() + 13
    im = cv2.copyMakeBorder(cv2.resize(255 - g[a:b, c:d], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=255)
    r = subprocess.run(["tesseract", "stdin", "stdout", *TESS], input=cv2.imencode(".png", im)[1].tobytes(), capture_output=True); return re.sub(r"\s+", " ", r.stdout.decode("utf-8", "replace")).strip()
for s in map(int, sys.argv[1].split(",")):
    t0 = time.time(); t = urllib.request.urlopen(urllib.request.Request(f"https://mokhtasrmedia.com/english/{s:03d}/", headers=H), timeout=60).read().decode()
    V = [(int(a), b.strip()) for a, b in re.findall(r'data-s="(\d+)"><b>[\d:]+</b><span[^>]*>([^<]+)<', t)]
    u = "https://mokhtasrmedia.com" + re.search(r'/media/v720/english/[^"\']+?\.(?:mp4|m4v)[^"\']*', t)[0]
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=600) as r, open("/tmp/v.mp4", "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)
    t1 = time.time(); p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "/tmp/v.mp4", "-an", "-vf", f"fps={FPS},crop={W}:{HH}:{X}:{Y}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
    G, n = [], 0                      # screens: [first frame, last frame, sum of the white, how many, small mask]
    while True:
        b = p.stdout.read(W * HH * 3)
        if len(b) < W * HH * 3: break
        q3 = np.frombuffer(b, np.uint8).reshape(HH, W, 3); g = q3.min(axis=2).copy(); g[q3.max(axis=2) - g > 62] = 0; m = g > 150;      # white only: the Arabic and the line under it are golden
        k = int(m.sum()); small = cv2.resize(m.astype(np.uint8) * 255, (W // 4, HH // 4), interpolation=cv2.INTER_AREA) > 60
        if k > 500:
            if G and G[-1][1] >= n - 2 and (small ^ G[-1][4]).sum() < .12 * max((small | G[-1][4]).sum(), 1): q = G[-1]; q[1] = n; q[2] += g; q[3] += 1; q[4] = small
            else: G.append([n, n, g.astype(np.float32), 1, small])
        n += 1
    out = []
    for a, b, w, c, _ in G:
        if c < 2: continue            # one screen turning into the next
        x = ocr(np.clip(w / c, 0, 255).astype(np.uint8))
        if len(x) > 1: out.append([round(a / FPS, 1), round((b + 1) / FPS, 1), x])
    json.dump({"v": V, "scr": out, "dur": n / FPS}, open(f"cap/ocr_{s}.json", "w"), ensure_ascii=False)
    print(f"{s}: {os.path.getsize('/tmp/v.mp4') / 1e6:.0f} MB, {n / FPS / 60:.1f} min, {len(out)} screens, {sum(len(x[2].split()) for x in out)} words; download {t1 - t0:.0f}s, reading {time.time() - t1:.0f}s", flush=True)
    if os.environ.get("SHOW"):
        for x in out[:int(os.environ["SHOW"])]: print("   ", x)
