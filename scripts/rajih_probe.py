"""Karim Rajih (Hafs) and Khalid bin Ali Al-Ghamdi: which files can a web page open for good, at way2quran, mp3quran, archive.org and Midad."""
import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u, rng=None, n=None, quiet=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e:
        if not quiet: print("  !", u[:160], e)
        return None, b""
r, b = get("https://mp3quran.net/api/v3/reciters?language=ar"); j = json.loads(b or b'{"reciters":[]}')
print("mp3quran:", [(x["name"], [(m["id"], m["name"], m["server"], m["surah_total"]) for m in x["moshaf"]]) for x in j["reciters"] if any(k in x["name"] for k in ("راجح", "خالد الغامدي", "خالد بن علي", "الغامدي"))])
r, b = get("https://mp3quran.net/api/v3/ayat_timing/reads"); j = json.loads(b or b"[]"); print("timings:", [(x["id"], x["name"], x.get("folder_url")) for x in j if any(k in x["name"] for k in ("راجح", "الغامدي"))])
r, b = get("https://quranicaudio.com/api/qaris"); 
try: print("quranicaudio:", [(q.get("id"), q.get("name"), q.get("relative_path"), q.get("section_id")) for q in json.loads(b) if re.search(r"ghamd|rajih|rajeh|karim", (q.get("name") or "") + (q.get("relative_path") or ""), re.I)])
except Exception as e: print("quranicaudio", e)
for q in ('"كريم راجح" AND mediatype:audio', '(karim AND (rajih OR rajeh OR rajeh)) AND mediatype:audio', '"خالد الغامدي" AND mediatype:audio', '(khalid AND ghamdi) AND mediatype:audio', '(khaled AND ghamdi) AND mediatype:audio'):
    r, b = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode([("q", q), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "item_size"), ("rows", "40"), ("output", "json")])); print("== archive.org", q)
    for d in (json.loads(b)["response"]["docs"] if b else []): print("    ", d.get("identifier"), "|", str(d.get("title"))[:110], "|", round(int(d.get("item_size") or 0) / 1e6), "MB")
for u in ("https://way2quran.com/ar/reciters/khalid-bin-ali-al-ghamdi", "https://way2quran.com/ar/reciters/khalid-al-ghamdi", "https://way2quran.com/ar/reciters/khaled-al-ghamdi", "https://way2quran.com/ar/reciters/khaled-bin-ali-al-ghamdi", "https://way2quran.com/ar/reciters/khalid-ali-al-ghamdi", "https://way2quran.com/ar/reciters/muhammad-karim-saeed-rajeh"):
    r, b = get(u, quiet=True); t = b.decode("utf-8", "replace"); ti = re.search(r"<title>(.*?)</title>", t, re.S); print("==", u, r and r.status, len(t), ti and ti[1][:90]); print("     slugs", sorted(set(re.findall(r"media\.way2quran\.com/([a-z0-9\-]+/[a-z0-9\-]+)/", t)))[:20], "| recitationSlug", sorted(set(re.findall(r"recitationSlug=([a-z0-9\-]+)", t)))[:20])
r, b = get("https://way2quran.com/sitemap.xml"); t = b.decode("utf-8", "replace"); L = re.findall(r"<loc>(.*?)</loc>", t); print("== sitemap", len(t), L[:8]); more = [u for u in L if u.endswith(".xml")][:12]; S = set(L)
for u in more: S |= set(re.findall(r"<loc>(.*?)</loc>", get(u)[1].decode("utf-8", "replace")))
print("   reciters like it:", sorted({u for u in S if re.search(r"ghamdi|rajeh|rajih", u)})[:40])
for u in ("https://midad.com/recitation/52668",):
    r, b = get(u); t = b.decode("utf-8", "replace"); m = re.findall(r"https?://[^\"'\s<>]+?\.mp3[^\"'\s<>]*", t); print("== midad", len(t), [x[:140] for x in m[:4]])
    for x in m[:1]:
        x = x.replace("&amp;", "&"); r1, _ = get(x, "bytes=0-99", 100, True); print("   as the page gives it:", r1 and r1.status, r1 and r1.headers.get("Content-Range"), r1 and r1.headers.get("Access-Control-Allow-Origin"))
        r2, _ = get(x.split("?")[0], "bytes=0-99", 100, True); print("   the plain address:", r2 and r2.status, r2 and r2.headers.get("Content-Range"), r2 and r2.headers.get("Access-Control-Allow-Origin"))
