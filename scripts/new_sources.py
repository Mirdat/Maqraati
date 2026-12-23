"""Where the new recordings are: Ranjdar Azad Majid (midad, copies that stay), and Al-Mukhtasar in Arabic read aloud (podcasts), with the book's text."""
import json, re, sys, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u, rng=None, n=None, h=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(h or H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e: print("NS !", u[:170], str(e)[:120]); return None, b""
def ranjdar():
    r, b = get("https://mp3quran.net/api/v3/reciters?language=ar"); print("NS mp3quran", [(x["id"], x["name"], [(m["id"], m["name"], m["server"], m["surah_total"]) for m in x["moshaf"]]) for x in json.loads(b or b'{"reciters":[]}')["reciters"] if re.search(r"آزاد|ازاد|رنجد|ره ?نج|نجده", x["name"])])
    for p in (220057, 220081, 220103):
        r, b = get(f"https://midad.com/recitation/{p}"); t = b.decode("utf-8", "replace"); print("NS midad", p, re.findall(r"<title>([^<]*)", t)[:1], [x[:170] for x in re.findall(r"https?://[^\"'\s<>]+?\.mp3[^\"'\s<>]*", t)][:3], sorted(set(re.findall(r"midad\.com/collection/(\d+)", t)))[:4], re.findall(r"/collection/(\d+)[^>]*>[^<]*حدر", t)[:2])
    for q in ('("آزاد مجيد" OR "ازاد مجيد" OR "ئازاد مەجید" OR رنجدر OR ڕەنجدەر OR "ره نجده ر")', '(ranjdar OR renjdar OR ranjder OR "azad majid" OR "azad majeed" OR rangdar)'):
        r, b = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode([("q", q + " AND mediatype:audio"), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "item_size"), ("rows", "40"), ("output", "json")]))
        for d in (json.loads(b)["response"]["docs"] if b else []): print("NS archive", d["identifier"], "|", str(d.get("title"))[:110], "|", round(int(d.get("item_size") or 0) / 1e6), "MB")
def feed(u):
    r, b = get(u, h={"User-Agent": "Mozilla/5.0"}); t = b.decode("utf-8", "replace"); I = re.findall(r"<item>(.*?)</item>", t, re.S); ttl = re.search(r"<title>(.*?)</title>", t, re.S)
    print("NS FEED", u, "|", ttl and ttl[1][:120], "|", len(I), "episodes |", (re.search(r"<description>(.*?)</description>", t, re.S) or [0, ""])[1][:300].replace("\n", " "))
    for q in I[:4] + I[-4:]: print("NS   ", re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(r"<title>(.*?)</title>", q, re.S) or [0, ""])[1])[:110], "|", (re.search(r"<itunes:duration>(.*?)<", q) or [0, ""])[1], "|", (re.search(r'<enclosure[^>]*url="([^"]+)"', q) or [0, ""])[1][:170])
def mukhtasar():
    S = {}
    for c in ("sa", "eg", "us", "my"):
        for q in ("المختصر في تفسير القرآن الكريم", "المختصر في التفسير", "دار المختصر", "المختصر الطبعة السابعة", "Al-Mukhtasar tafsir"):
            r, b = get("https://itunes.apple.com/search?" + urllib.parse.urlencode({"term": q, "media": "podcast", "country": c, "limit": 50}))
            for x in json.loads(b or b'{"results":[]}')["results"]: S[x.get("feedUrl") or x["collectionId"]] = (x["collectionName"], x["artistName"], x.get("trackCount"))
    for u, v in S.items(): print("NS itunes", u, v)
    for u, v in S.items():
        if str(u).startswith("http") and re.search(r"المختصر|[Mm]u?o?khtas", v[0] + v[1]): feed(u)
def text():
    for u in ("https://quranenc.com/api/v1/translations/list/ar", "https://quranenc.com/api/v1/translation/sura/arabic_mokhtasar/112", "https://surahapp.com/", "https://surah.app/", "https://mokhtasr.com/", "https://mokhtasr.com/ar", "https://api.surahapp.com/", "https://read.surahapp.com/"):
        r, b = get(u); t = b.decode("utf-8", "replace"); print("NS text", u, r and r.geturl(), r and r.status, r and r.headers.get("Content-Type"), len(t), re.findall(r"<title>([^<]*)", t)[:1], [x["key"] + " " + x["title"][:50] + " v" + str(x.get("version")) for x in json.loads(t)["translations"] if "mokhtasar" in x["key"] and x["language_iso_code"] in ("ar", "en")] if "translations/list" in u and t else t[:200].replace("\n", " ") if "sura/" in u else sorted(set(re.findall(r'href="([^"]{4,90})"', t)))[:25])
for a in sys.argv[1:]: globals()[a]()
