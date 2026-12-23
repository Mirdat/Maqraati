"""Where the English Al-Mukhtasar can be read by an app: quran.com's API and others (open CORS?), by page and by surah."""
import json, re, time, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60); return r, r.read()
    except Exception as e: print("  !", u, e); return None, b""
hd = lambda r: {k: r.headers.get(k) for k in ("Content-Type", "Access-Control-Allow-Origin", "Cache-Control", "RateLimit-Limit") if r and r.headers.get(k)}
r, b = get("https://api.quran.com/api/v4/resources/tafsirs"); print("quran.com", r and r.status, hd(r) if r else "")
T = json.loads(b)["tafsirs"] if b else []
for x in T: print("  ", x["id"], x["slug"], "|", x["name"], "|", x["author_name"], "|", x["language_name"])
ids = [x for x in T if re.search("mokhtas|mukhtas|abridged", (x["slug"] + x["name"]).lower())]
for x in ids:
    if x["language_name"] not in ("english", "arabic", "malay", "indonesian"): continue
    for u in (f"https://api.quran.com/api/v4/tafsirs/{x['id']}/by_ayah/2:255", f"https://api.quran.com/api/v4/tafsirs/{x['slug']}/by_page/50", f"https://api.quran.com/api/v4/tafsirs/{x['slug']}/by_chapter/112"):
        r, b = get(u)
        if b: j = json.loads(b); t = j.get("tafsir") or {}; tt = j.get("tafsirs") or []; print("    ", x["slug"], u.split("/")[-2], r.status, hd(r), list(j), "text", len(t.get("text", "")), "|", [(q.get("verse_key"), len(q.get("text", ""))) for q in tt][:12], j.get("pagination")); time.sleep(.5)
r, b = get("https://cdn.jsdelivr.net/gh/spa5k/tafsir_api@main/tafsir/editions.json"); print("spa5k", r and r.status, hd(r) if r else "")
for x in (json.loads(b) if b else []):
    if x.get("language_name") in ("english", "arabic") or "mokht" in x.get("slug", ""): print("  ", x.get("id"), x.get("slug"), "|", x.get("name"), "|", x.get("author_name"), "|", x.get("source"))
for u in ("https://mokhtasr.com/", "https://mokhtasr.com/en", "https://mokhtasr.com/robots.txt"):
    r, b = get(u); t = b.decode("utf-8", "replace"); print(u, r and r.status, hd(r) if r else "", r and r.geturl(), len(t), re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S))[:900]); print("    links:", sorted(set(re.findall(r'href="([^"]+)"', t)))[:60])
