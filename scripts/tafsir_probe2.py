"""Where Al-Mukhtasar can be heard ayah by ayah, second look: QuranEnc's audio page, the publisher's podcast, KSU Ayat, archive.org, mokhtasrmedia."""
import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io"}
K = re.compile("mokh?tas|mukhtas|مختصر", re.I)
def get(u, rng=None, n=None, quiet=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e:
        if not quiet: print("  !", u, e)
        return None, b""
def ctx(t, rx, n=8, w=160):
    for m in list(re.finditer(rx, t))[:n]: print("     ", re.sub(r"\s+", " ", t[max(0, m.start() - w):m.end() + w]))
for u in ("https://quranenc.com/en/audio", "https://quranenc.com/ar/audio", "https://quranenc.com/ar/audio/player"):
    r, b = get(u); t = b.decode("utf-8", "replace"); print("==", u, len(t), "slugs", sorted(set(re.findall(r'(?:data-(?:audio-)?slug|data-key|data-id)="([^"]+)"', t)))[:120]); print("   links", sorted(set(re.findall(r'href="([^"]*audio[^"]*)"', t)))[:60]); ctx(t, K)
r, b = get("https://itunes.apple.com/lookup?id=1845074221"); j = json.loads(b or b"{}"); x = (j.get("results") or [{}])[0]; print("== podcast", {k: x.get(k) for k in ("collectionName", "artistName", "feedUrl", "trackCount")})
if x.get("feedUrl"):
    r, b = get(x["feedUrl"]); t = b.decode("utf-8", "replace"); it = re.findall(r"<item>(.*?)</item>", t, re.S); print("   feed", len(t), "items", len(it), "CORS", r and r.headers.get("Access-Control-Allow-Origin")); print("  ", re.sub(r"\s+", " ", t[:900]))
    for q in it[:4] + it[-3:]: print("   -", re.sub(r"\s+", " ", q)[:900])
    print("   titles:", [re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(r"<title>(.*?)</title>", q, re.S) or [0, ""])[1]).strip()[:60] for q in it][:130])
    e = re.findall(r'<enclosure[^>]*url="([^"]+)"', t)
    for u in e[:2]:
        r, b = get(u.replace("&amp;", "&"), "bytes=0-2000", 2000); print("   file", u[:200], r and r.status, r and r.geturl()[:200], r and {k: r.headers.get(k) for k in ("Content-Type", "Content-Range", "Access-Control-Allow-Origin")})
for u in ("https://quran.ksu.edu.sa/m.php", "https://quran.ksu.edu.sa/ayat/?l=ar", "https://quran.ksu.edu.sa/index.php"):
    r, b = get(u); t = b.decode("utf-8", "replace"); js = [urllib.parse.urljoin(u, s) for s in re.findall(r'src="([^"]+\.js[^"]*)"', t)]; print("==", u, js[:12]); ctx(t, K, 4)
    for s in js:
        if "jquery" in s: continue
        _, c = get(s, quiet=True); c = c.decode("utf-8", "replace"); h = K.findall(c); m = re.findall(r"[A-Za-z_\-]+_\d+kbps", c); print("   js", s, len(c), "hits", len(h), sorted(set(m))[:60]); ctx(c, K, 6)
for q in ("mukhtasar english audio quran tafsir", "mokhtasar english explanation glorious quran audio", "abridged explanation of the quran audio english"):
    r, b = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({"q": f"({q}) AND mediatype:audio", "fl[]": "identifier,title,creator", "rows": 15, "output": "json"})); print("== archive.org", q)
    for d in (json.loads(b)["response"]["docs"] if b else []): print("    ", d)
r, b = get("https://mokhtasr.com/en"); t = b.decode("utf-8", "replace"); print("== mokhtasr.com links", sorted(set(re.findall(r'href="([^"]+)"', t)))[:70])
r, b = get("https://mokhtasrmedia.com/"); t = b.decode("utf-8", "replace"); print("== mokhtasrmedia.com", len(t), sorted(set(re.findall(r'href="(/[^"]*)"', t)))[:80]); ctx(t, r"(?i)audio|mp3", 6)
