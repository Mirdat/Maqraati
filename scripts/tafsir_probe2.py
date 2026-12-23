"""Where Al-Mukhtasar can be heard ayah by ayah (above all in English), with files a web page may open."""
import json, re, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
K = re.compile("mokh?tas|mukhtas|moukhtas|مختصر|abridged|brief exp", re.I)
def get(u, rng=None, n=None, quiet=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e:
        if not quiet: print("  !", u, e)
        return None, b""
def walk(o, path=""):
    if isinstance(o, dict):
        if any(isinstance(v, str) and K.search(v) for v in o.values()): print("   HIT", path, json.dumps({k: v for k, v in o.items() if not isinstance(v, (list, dict))}, ensure_ascii=False)[:400], [k for k, v in o.items() if isinstance(v, (list, dict))], json.dumps([v for v in o.values() if isinstance(v, list)], ensure_ascii=False)[:500])
        for k, v in o.items(): walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): walk(v, path + f"[{i}]")
for u in ("https://mp3quran.net/api/v3/reciters?language=ar", "https://mp3quran.net/api/v3/reciters?language=eng", "https://mp3quran.net/api/v3/ayat_timing/reads", "https://mp3quran.net/api/v3/tafasir?language=ar", "https://mp3quran.net/api/v3/tafsir?language=ar", "https://mp3quran.net/api/v3/moshaf?language=ar", "https://mp3quran.net/api/v3/audio_translations?language=ar", "https://mp3quran.net/api/v3/languages",
          "https://everyayah.com/data/recitations.js", "https://api.quran.com/api/v4/resources/recitations", "https://api.alquran.cloud/v1/edition?format=audio", "https://quranenc.com/api/v1/translations/list", "https://api.qurancdn.com/api/qdc/audio/reciters"):
    r, b = get(u); t = b.decode("utf-8", "replace"); print("==", u, r and r.status, r and r.headers.get("Access-Control-Allow-Origin"), len(t), "hits", len(K.findall(t)))
    try: walk(json.loads(t))
    except Exception:
        for m in list(K.finditer(t))[:5]: print("   ", t[max(0, m.start() - 150):m.end() + 150].replace("\n", " "))
for u in ("https://quranenc.com/en/browse/english_mokhtasar/112", "https://quranenc.com/ar/browse/english_mokhtasar/112", "https://quranenc.com/ar/browse/arabic_mokhtasar/112", "https://quranenc.com/en/home/audio", "https://quranenc.com/en/browse/english_rwwad/112", "https://quran.ksu.edu.sa/index.php", "https://quran.ksu.edu.sa/ayat/?l=ar", "https://quran.ksu.edu.sa/m.php", "https://mokhtasr.com/en", "https://mokhtasr.com/en/audio", "https://everyayah.com/data/", "https://everyayah.com/data/translations/", "https://everyayah.com/data/English/"):
    r, b = get(u); t = b.decode("utf-8", "replace"); print("==", u, r and r.status, len(t), "| mp3:", sorted(set(re.findall(r'[^"\'\s<>()]+\.(?:mp3|ogg|m4a)', t)))[:6])
    for m in list(re.finditer(r"(?i)audio|صوت", t))[:6]: print("     ", re.sub(r"\s+", " ", t[max(0, m.start() - 90):m.end() + 110]))
for u in ("https://d.quranenc.com/data/audio/english_mokhtasar/112001.mp3", "https://d.quranenc.com/data/audio/english_mokhtasar/112/001.mp3", "https://quranenc.com/audio/english_mokhtasar/112001.mp3", "https://d.quranenc.com/data/audio/english_rwwad/112001.mp3", "https://d.quranenc.com/data/audio/arabic_mokhtasar/112001.mp3",
          "https://everyayah.com/data/English/Mokhtasar/112001.mp3", "https://quran.ksu.edu.sa/ayat/mp3/English_Mokhtasar_64kbps/112001.mp3", "https://quran.ksu.edu.sa/ayat/mp3/Mokhtasar_en/112001.mp3"):
    r, b = get(u, "bytes=0-99", 100, True); print("  file", u, r and r.status, r and r.headers.get("Content-Type"), r and r.headers.get("Content-Range"), r and r.headers.get("Access-Control-Allow-Origin"))
