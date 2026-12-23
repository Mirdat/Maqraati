"""Which published English text of Al-Mukhtasar is the one read in the recordings? Prints a few verses from each place that has it."""
import json, re, sys, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36"}
A = [(2, 254), (24, 59), (24, 60), (36, 12), (12, 4), (55, 33), (78, 31), (112, 2), (109, 3)]
def get(u, n=None, quiet=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=90); return r, (r.read(n) if n else r.read())
    except Exception as e:
        if not quiet: print("  !", u, e)
        return None, b""
tx = lambda b: b.decode("utf-8", "replace")
clean = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()
print("== QuranEnc"); r, b = get("https://quranenc.com/api/v1/translations/list/en"); 
for x in (json.loads(b)["translations"] if b else []): print("  ", x["key"], x["version"], x["title"][:80])
for s, a in A:
    r, b = get(f"https://quranenc.com/api/v1/translation/aya/english_mokhtasar/{s}/{a}"); print("  ", s, a, json.loads(b)["result"]["translation"][:330] if b else None)
print("== mokhtasr.com")
for u in ("https://mokhtasr.com/en", "https://mokhtasr.com/", "https://mokhtasr.com/en/quran", "https://mokhtasr.com/robots.txt", "https://mokhtasr.com/sitemap.xml"):
    r, b = get(u); t = tx(b); print(u, r and r.status, r and r.geturl(), len(t), "title", (re.findall(r"<title>(.*?)</title>", t, re.S) or [""])[0][:120])
    L = sorted(set(urllib.parse.urljoin(u, h) for h in re.findall(r'(?:href|src)="([^"#]+)"', t))); print("   links", len(L), [l for l in L if not re.search(r"\.(css|png|jpg|svg|woff2?|ico)(\?|$)", l)][:80])
    print("   text", clean(re.sub(r"(?s)<(script|style).*?</\1>", " ", t))[:500])
print("== mokhtasrmedia.com")
for u in ("https://mokhtasrmedia.com/english/", "https://mokhtasrmedia.com/english/112/", "https://mokhtasrmedia.com/"):
    r, b = get(u); t = tx(b); print(u, r and r.status, len(t), "title", (re.findall(r"<title>(.*?)</title>", t, re.S) or [""])[0][:120]); 
    L = sorted(set(urllib.parse.urljoin(u, h) for h in re.findall(r'(?:href|src)="([^"#]+)"', t))); print("   links", len(L), [l for l in L if not re.search(r"/english/\d+/$|\.(css|png|jpg|svg|woff2?|ico)(\?|$)", l)][:80])
    if "112" in u: print("   text", clean(re.sub(r"(?s)<(script|style).*?</\1>", " ", t))[:3000])
print("== archive.org")
seen = set()
for q in ('title:("brief explanation" AND glorious AND quran)', "mokhtasar english tafsir center", "al-mukhtasar interpreting noble quran english", 'creator:("Tafsir Center")'):
    r, b = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({"q": f"({q}) AND mediatype:texts", "fl[]": "identifier,title,creator,date,language", "rows": 25, "output": "json"})); print("--", q)
    for d in (json.loads(b)["response"]["docs"] if b else []):
        if d["identifier"] not in seen: seen.add(d["identifier"]); print("    ", d)
