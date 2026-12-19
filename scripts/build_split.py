"""Download full-surah recordings and split them into ayahs by finding the pauses.
Same method as the app's in-phone splitter: energy-based pause detection, then a
dynamic-programming fit of ayah boundaries to the ayahs' text lengths.
Writes data/<name>.json = {"<surah>": {"u": mp3_url, "segs": [[start,end],...]}}"""
import html as html_mod, json, re, subprocess, sys, os, urllib.request, urllib.parse
import numpy as np

NAME, PAGES = sys.argv[1], sys.argv[2]
Q = json.load(open("quran.json"))
OUT = f"data/{NAME}.json"
os.makedirs("data", exist_ok=True)
res = json.load(open(OUT)) if os.path.exists(OUT) else {}
UA = {"User-Agent": "Mozilla/5.0 (Maqraati builder)"}

def get(url, binary=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read() if binary else r.read().decode("utf-8", "replace")

def letters(t):
    return max(3, len(re.sub(r"[^\u0621-\u064A]", "", t)))

def analyse(path):
    SR = 8000
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    W = 400; F = len(x) // W
    R = np.sqrt((x[:F * W].reshape(F, W) ** 2).mean(1))
    so = np.sort(R); pc = lambda q: so[int(q * (F - 1))]
    floor, med = pc(.08), pc(.5); thr = floor + (med - floor) * .18; dt = W / SR
    ss = int(np.argmax(R >= thr)); se = F - 1 - int(np.argmax(R[::-1] >= thr))
    cand = []; i = ss
    while i <= se:
        if R[i] < thr:
            j = i
            while j <= se and R[j] < thr: j += 1
            ln = (j - i) * dt
            if ln >= .22: cand.append(((i + j) / 2 * dt, ln, i * dt, j * dt))
            i = j
        else: i += 1
    return dict(cand=cand, ss=ss * dt, se=(se + 1) * dt, dur=len(x) / SR)

def split(s, an):
    n = len(Q["t"][s - 1]); L = [letters(t) for t in Q["t"][s - 1]]; sumL = sum(L)
    starts = [(an["ss"], an["ss"])] + [(c[0], c[3]) for c in an["cand"][:8]]
    best = None
    for st_t, st_b in starts:
        P = [c for c in an["cand"] if st_t + .3 < c[0] < an["se"] - .3]
        pts = [st_b] + [c[0] for c in P] + [an["se"]]; gl = [0] + [c[1] for c in P] + [0]; M = len(pts)
        tot = an["se"] - st_b; exp = [tot * l / sumL for l in L]
        INF = float("inf"); dp = [[INF] * M for _ in range(n)]; bk = [[-1] * M for _ in range(n)]
        for j in range(1, M):
            d = pts[j] - pts[0]; e = exp[0]
            if d < .25 * e or d > 3.5 * e or (n > 1 and j == M - 1): continue
            dp[0][j] = ((d - e) / e) ** 2 - .35 * min(1, gl[j] / .8)
        for a in range(1, n):
            e = exp[a]
            for j in range(a + 1, M):
                if a < n - 1 and j == M - 1: continue
                if a == n - 1 and j != M - 1: continue
                for k in range(j - 1, a - 1, -1):
                    d = pts[j] - pts[k]
                    if d > 3.5 * e: break
                    if d < .25 * e or dp[a - 1][k] == INF: continue
                    c = dp[a - 1][k] + ((d - e) / e) ** 2 - (.35 * min(1, gl[j] / .8) if j < M - 1 else 0)
                    if c < dp[a][j]: dp[a][j] = c; bk[a][j] = k
        cost = dp[n - 1][M - 1]
        if cost == INF:
            cuts = [st_b]; acc = st_b
            for l in L: acc += tot * l / sumL; cuts.append(acc)
        else:
            cuts = []; j = M - 1
            for a in range(n - 1, -1, -1):
                cuts.insert(0, pts[j]); j = bk[a][j] if a > 0 else 0
            cuts.insert(0, pts[0])
        if best is None or cost < best[0]: best = (cost, cuts)
    cuts = best[1]; segs = []
    for a in range(n):
        s0 = max(0, cuts[0] - .12) if a == 0 else cuts[a]
        e0 = min(an["dur"], cuts[n] + .25) if a == n - 1 else cuts[a + 1]
        segs.append([round(s0, 3), round(e0, 3)])
    return segs

for line in open(PAGES):
    if not line.strip(): continue
    s, pid = map(int, line.split())
    if str(s) in res: continue
    try:
        html = None
        for path in ("quran", "q"):
            try: html = get(f"https://tilawatalharamain.com/{path}/{pid}"); break
            except Exception as e: err = e
        if html is None: print(s, "page failed:", err); continue
        m = re.search(r'"(https://media\.altilawat\.com/[^"]+?\.(?:mp3|m4a|aac|ogg))"', html) or \
            re.search(r"(https://media\.altilawat\.com/[^\s\"<>]+?\.(?:mp3|m4a|aac|ogg))", html)
        if not m: print(s, "no audio link"); continue
        print(s, "link:", m.group(1), flush=True)
        url = urllib.parse.quote(html_mod.unescape(m.group(1)), safe=":/%'()-._~!$&*+,;=@")
        tmp = f"/tmp/{s}.audio"
        open(tmp, "wb").write(get(url, True))
        segs = split(s, analyse(tmp)); os.remove(tmp)
        res[str(s)] = {"u": url, "segs": segs}
        print(s, url, len(segs), "ayahs", flush=True)
        json.dump(res, open(OUT, "w"), separators=(",", ":"))
    except Exception as e:
        print(s, "failed:", e, flush=True)
json.dump(res, open(OUT, "w"), separators=(",", ":"))
print("done", len(res), "surahs")
