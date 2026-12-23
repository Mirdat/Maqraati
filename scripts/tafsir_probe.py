"""What the tafsir sources offer: QuranEnc (Al-Mukhtasar, text by ayah) and mokhtasrmedia.com (Al-Mukhtasar, English video by surah)."""
import json, re, sys, time, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u, rng=None, n=None):
    h = dict(H, **({"Range": rng} if rng else {}))
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60); b = r.read(n) if n else r.read(); return r, b
    except Exception as e: print("  !", u, e); return None, b""
hd = lambda r: {k: r.headers.get(k) for k in ("Content-Type", "Content-Length", "Access-Control-Allow-Origin", "Accept-Ranges", "Content-Range", "X-Frame-Options", "Content-Security-Policy", "Cross-Origin-Resource-Policy", "Cache-Control") if r and r.headers.get(k)}
r, b = get("https://quranenc.com/api/v1/translations/list")
L = json.loads(b)["translations"] if b else []
print("translations", len(L)); 
for x in L:
    if "mokhtasar" in x["key"] or x["language_iso_code"] in ("en", "ar", "ms"): print("  ", x["key"], x["version"], time.strftime("%Y-%m-%d", time.gmtime(int(x["last_update"]))), "|", x["title"], "|", (x["description"] or "")[:150])
for u in ("https://quranenc.com/api/v1/tafsirs/list", "https://quranenc.com/api/v1/tafsirs/list/ar"):
    r, b = get(u); print(u, r and r.status, b[:1500].decode("utf-8", "replace"))
for key in ("english_mokhtasar", "arabic_mokhtasar"):
    tot = 0; na = 0; empty = []; fn = 0
    for s in range(1, 115):
        r, b = get(f"https://quranenc.com/api/v1/translation/sura/{key}/{s}")
        if not b: print(key, "sura", s, "nothing"); break
        if s == 1: print(key, r.status, hd(r))
        j = json.loads(b)["result"]; tot += len(b); na += len(j); empty += [(s, x["aya"]) for x in j if not (x["translation"] or "").strip()]; fn += sum(1 for x in j if x.get("footnotes"))
        if s in (1, 112): print("   ", s, [len(x["translation"]) for x in j], "starts:", [x["translation"][:25] for x in j][:3], "keys", list(j[0]))
        time.sleep(.3)
    print(key, "ayahs", na, "bytes", tot, "empty", empty[:20], len(empty), "with footnotes", fn)
print("\n=== mokhtasrmedia.com"); r, b = get("https://mokhtasrmedia.com/robots.txt"); print(b[:600].decode("utf-8", "replace"))
r, b = get("https://mokhtasrmedia.com/english/"); t = b.decode("utf-8", "replace"); print(hd(r), len(t)); i = t.find("001_english"); print(re.sub(r"\s+", " ", t[max(0, i - 2500):i + 1800]))
r, b = get("https://mokhtasrmedia.com/english/001/"); t = b.decode("utf-8", "replace"); print("\n--- 001", hd(r), len(t)); i = t.find("<body"); print(re.sub(r"\s+", " ", t[i:i + 7000]))
for u in re.findall(r'https?://[^"\']+?\.(?:mp4|m4v)[^"\']*|/media/[^"\']+?\.(?:mp4|m4v)[^"\']*', t)[:2] + ["https://mokhtasrmedia.com/media/v720/english/001_english.mp4", "https://mokhtasrmedia.com/media/v720/english/006_english.m4v", "https://mokhtasrmedia.com/english/posters/001.jpg"]:
    u = u if u.startswith("http") else "https://mokhtasrmedia.com" + u; r, b = get(u, "bytes=0-2000", 2000); print(u, r and r.status, hd(r) if r else None)
