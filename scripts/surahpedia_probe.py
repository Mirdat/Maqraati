"""The Arabic text of Al-Mukhtasar (7th edition) at surahpedia.com (Tafsir Center): how its pages are numbered, and what its interface for developers offers."""
import json, re, sys, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Accept-Language": "ar"}
def get(u):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60); return r, r.read().decode("utf-8", "replace")
    except Exception as e: print("SP !", u, str(e)[:150]); return None, ""
for u in ("https://surahpedia.com/ar/projects/33", "https://surahpedia.com/ar/projects/33/5618", "https://surahpedia.com/robots.txt", "https://surahpedia.com/ar", "https://surahpedia.com/api", "https://surahpedia.com/api/documentation", "https://surahpedia.com/ar/api", "https://surahpedia.com/ar/developers", "https://surahpedia.com/docs", "https://api.surahpedia.com/", "https://surahpedia.com/ar/terms", "https://surahpedia.com/ar/about"):
    r, t = get(u)
    if not r: continue
    L = sorted(set(re.findall(r'href="([^"]{2,140})"', t))); print("SP", u, "->", r.geturl(), r.headers.get("Content-Type"), len(t), re.findall(r"<title>([^<]*)", t)[:1]); print("SP   links", [x for x in L if re.search(r"api|doc|dev|term|polic|licen|project|postman|swagger", x, re.I)][:30], len(L))
    if "projects/33" in u:
        s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S); s = re.sub(r"<[^>]+>", " ", s); s = re.sub(r"\s+", " ", s); print("SP   text", s[:900]); print("SP   scripts", re.findall(r'<script[^>]*src="([^"]+)"', t)[:8], [x[:200] for x in re.findall(r"wire:[a-z.-]+=\"[^\"]{0,120}", t)[:6]])
    if "robots" in u: print("SP   ", t[:400])
