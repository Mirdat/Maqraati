"""Do the tafsir files that the app reads open for a web page (status, CORS), and are they whole? Every surah, both languages."""
import json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
app = open("index.html", encoding="utf-8").read()
base = re.search(r'TFX="([^"]+)"', app)[1]; slugs = re.findall(r'(?:ar|en)-tafsir-al-mukhtasar', re.search(r"TFS=\{[^}]+\}", app)[0]); N = [len(x) for x in json.load(open("quran.json", encoding="utf-8"))["t"]]
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io"}
def one(j):
    slug, s = j; u = f"{base}{slug}/{s}.json"
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60); d = json.loads(r.read()); d = d.get("ayahs", d) if isinstance(d, dict) else d
        return slug, s, r.status, r.headers.get("Access-Control-Allow-Origin"), N[s - 1] - len({x["ayah"] for x in d if x["text"].strip()})
    except Exception as e: return slug, s, str(e), None, None
R = list(ThreadPoolExecutor(6).map(one, [(g, s) for g in slugs for s in range(1, 115)]))
print(base); print("files", len(R), "| opened", sum(r[2] == 200 for r in R), "| CORS *", sum(r[3] == "*" for r in R), "| ayahs without their own text", {g: sum(r[4] or 0 for r in R if r[0] == g) for g in slugs}); print("problems:", [r for r in R if r[2] != 200][:10])
def head(u):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60); return r.status
    except Exception as e: return str(e)
V = [int(x) for x in re.search(r'MKV=new Set\("([\d ]+)"', app)[1].split()]; S = list(ThreadPoolExecutor(4).map(lambda s: head(f"https://mokhtasrmedia.com/english/{s:03d}/"), V)); print("video pages", len(V), "open", S.count(200), [(v, x) for v, x in zip(V, S) if x != 200][:5])
