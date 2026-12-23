"""Al-Mukhtasar in Arabic, read aloud (Dar Al-Mukhtasar's podcast): the episodes, and what is heard in the first minutes of some."""
import json, os, re, subprocess, sys, urllib.request
from faster_whisper import WhisperModel
FEED = "https://anchor.fm/s/fbad4c00/podcast/rss"
t = urllib.request.urlopen(urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read().decode("utf-8", "replace"); E = {}
for q in re.findall(r"<item>(.*?)</item>", t, re.S):
    ti = re.search(r"<title>(.*?)</title>", q, re.S)[1]; n = re.search(r"\b(\d{3})\b", ti); u = re.search(r'<enclosure[^>]*url="([^"]+)"[^>]*length="(\d+)"[^>]*type="([^"]+)"', q); d = re.search(r"<itunes:duration>(.*?)<", q)
    if not n or not u: print("MA ?", ti); continue
    if int(n[1]) in E: print("MA twice", ti)
    E[int(n[1])] = (u[1].replace("&amp;", "&"), int(u[2]), u[3], d[1], ti[:60])
sec = lambda v: sum(int(x) * 60 ** k for k, x in enumerate(reversed(v.split(":"))))
print("MA episodes", len(E), "missing", [s for s in range(1, 115) if s not in E], "hours", round(sum(sec(e[3]) for e in E.values()) / 3600, 1)); print("MA kbps", sorted({round(e[1] * 8 / 1000 / sec(e[3])) for e in E.values()}), sorted({e[2] for e in E.values()}))
print("MA lengths", {s: E[s][3] for s in sorted(E)})
wm = WhisperModel(sys.argv[1], device="cpu", compute_type="int8", cpu_threads=os.cpu_count())
for q in sys.argv[2:]:
    s, _, m = q.partition(":"); a, _, b = (m or "0-240").partition("-"); s = int(s)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", a, "-t", str(int(b) - int(a)), "-i", E[s][0], "-ac", "1", "-ar", "16000", "/tmp/x.wav"], check=True)
    seg, _ = wm.transcribe("/tmp/x.wav", language="ar", beam_size=2, vad_filter=False, condition_on_previous_text=False)
    print(f"MA == {s} from {a}s")
    for g in seg: print(f"MA   {int(a) + g.start:7.1f} {g.text.strip()}", flush=True)
r = urllib.request.urlopen(urllib.request.Request(E[112][0], headers={"User-Agent": "Mozilla/5.0", "Origin": "https://mirdat.github.io", "Range": "bytes=0-99"}), timeout=60); print("MA opens", r.geturl()[:120], r.status, r.headers.get("Access-Control-Allow-Origin"), r.headers.get("Content-Range"), r.headers.get("Content-Type"))
