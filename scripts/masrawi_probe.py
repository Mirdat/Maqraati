"""Ahmad Isa Al-Ma'sarawi: where his recitations are, and which copies a browser may play."""
import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u, rng=None, n=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e: print("  !", u[:160], e); return None, b""
NAME = r"معصراوي|معصراوى|[Mm]a.?a?sara?wi|[Mm]asrawi"
r, b = get("https://mp3quran.net/api/v3/reciters?language=ar"); j = json.loads(b or b'{"reciters":[]}')
print("== mp3quran", [(x["id"], x["name"], [(m["id"], m["name"], m["server"], m["surah_total"]) for m in x["moshaf"]]) for x in j["reciters"] if re.search(NAME, x["name"])])
r, b = get("https://mp3quran.net/api/v3/ayat_timing/reads"); j = json.loads(b or b"[]"); print("   timings", [(x["id"], x["name"], x.get("folder_url")) for x in j if re.search(NAME, x["name"])])
for u in ("https://surahquran.org/sheikh-5-sora-103-mp3.html", "https://surahquran.com/sheikh-5-sora-103-mp3.html", "https://surahquran.org/sheikh-qari-5.html", "https://surahquran.com/sheikh-qari-5.html"):
    r, b = get(u); t = b.decode("utf-8", "replace"); print("==", u, r and r.status, len(t), re.findall(r"<title>([^<]*)", t)[:1], sorted(set(re.findall(r"https?://[^\"'\s<>]+?\.mp3", t)))[:6], sorted(set(re.findall(r"https?://[^\"'\s<>]*(?:mp3quran|download|audio|server)[^\"'\s<>]*", t)))[:10])
r, b = get("https://download.quranicaudio.com/quran/"); t = b.decode("utf-8", "replace"); print("== quranicaudio", re.findall(r'href="([^"]*(?:m[a]*sar|maas|issa|essa)[^"]*)"', t, re.I))
r, b = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode([("q", '(المعصراوي OR المعصراوى OR masrawi OR maasarawi OR maasrawi OR almasrawi) AND mediatype:audio'), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "item_size"), ("rows", "80"), ("output", "json")]))
for d in (json.loads(b)["response"]["docs"] if b else []): print("  archive", d["identifier"], "|", str(d.get("title"))[:110], "|", round(int(d.get("item_size") or 0) / 1e6), "MB")
