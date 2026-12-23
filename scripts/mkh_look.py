"""First look at the English Al-Mukhtasar episodes (publisher's podcast): lengths, and what is said in a few of them, with times."""
import json, re, subprocess, sys, urllib.request
UA = {"User-Agent": "Mozilla/5.0"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
t = get("https://anchor.fm/s/10a3af13c/podcast/rss").decode("utf-8", "replace")
eps = {}
for q in re.findall(r"<item>(.*?)</item>", t, re.S):
    ti = re.sub(r"<!\[CDATA\[|\]\]>", "", re.search(r"<title>(.*?)</title>", q, re.S)[1]).strip()
    n = re.search(r"\((\d+)\)", ti); u = re.search(r'<enclosure[^>]*url="([^"]+)"[^>]*', q); d = re.search(r"<itunes:duration>(.*?)<", q); L = re.search(r'length="(\d+)"', u[0])
    print(ti[:50], "|", d and d[1], "|", L and L[1], "|", urllib.request.unquote(u[1].split("/play/")[1])[:140])
    if n: eps.setdefault(int(n[1]), []).append(u[1].replace("&amp;", "&"))
print("surahs", len(eps), "missing", [s for s in range(1, 115) if s not in eps], "double", [s for s in eps if len(eps[s]) > 1]); print("copyright", re.findall(r"<copyright>(.*?)</copyright>", t, re.S)[:1])
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
for spec in sys.argv[1].split(","):
    s, _, rng = spec.partition(":"); s = int(s); open("/tmp/a.mp3", "wb").write(get(eps[s][0]))
    print("== surah", s, subprocess.run("ffprobe -v error -show_entries stream=codec_name,bit_rate,sample_rate,channels:format=duration -of csv /tmp/a.mp3", shell=True, capture_output=True, text=True).stdout.replace("\n", " "), flush=True)
    cut = ""
    if rng: a, b = rng.split("-"); cut = f"-ss {a} -to {b}"
    subprocess.run(f"ffmpeg -v error -y {cut} -i /tmp/a.mp3 -ac 1 -ar 16000 /tmp/a.wav", shell=True, check=True)
    for lang in (None,):
        segs, info = m.transcribe("/tmp/a.wav", language=lang, multilingual=True, vad_filter=False, condition_on_previous_text=False, word_timestamps=False)
        print("   lang", info.language, info.language_probability)
        for g in segs: print(f"   {g.start:7.1f} {g.end:7.1f}  {g.text.strip()}", flush=True)
