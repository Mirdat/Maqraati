"""Where a reciter's recordings are: mp3quran (all riwayat, ayah timings) and surahquran.com.
  python3 scripts/find_reciter.py <part of his name in Arabic, a pattern> [surahquran number]"""
import json, re, sys, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36"}
def get(u):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60); return r, r.read()
    except Exception as e: print("FIND !", u[:160], e); return None, b""
r, b = get("https://mp3quran.net/api/v3/reciters?language=ar")
for x in json.loads(b or b'{"reciters":[]}')["reciters"]:
    if re.search(sys.argv[1], x["name"]):
        for m in x["moshaf"]: print("FIND mp3quran", x["id"], x["name"], "|", m["id"], m["name"], m["server"], m["surah_total"], "" if m["surah_total"] == 114 else m["surah_list"])
r, b = get("https://mp3quran.net/api/v3/ayat_timing/reads"); print("FIND timings", [(x["id"], x["name"], x.get("rewaya"), x.get("folder_url")) for x in json.loads(b or b"[]") if re.search(sys.argv[1], x["name"])])
if len(sys.argv) > 2: N = [sys.argv[2]]
else:
    r, b = get("https://surahquran.com/mp3-quran.html"); t = b.decode("utf-8", "replace"); N = sorted({n for n, w in re.findall(r'href="[^"]*sheikh-qari-(\d+)\.html"[^>]*>(.*?)</a>', t, re.S) if re.search(sys.argv[1], w)}); print("FIND surahquran list", len(t), N, len(set(re.findall(r"sheikh-qari-(\d+)", t))))
for n in N[:8]:
    for h in ("com", "org"):
        r, b = get(f"https://surahquran.{h}/sheikh-qari-{n}.html"); t = b.decode("utf-8", "replace"); print("FIND surahquran", h, n, re.findall(r"<title>([^<]*)", t)[:1], re.findall(r"الرواية[^<]*<[^>]*>[^<]*<?[^>]*>?[^<]*", t)[:2], sorted(set(re.findall(r"https?://[^\"'\s<>]*(?:mp3quran|archive|download/)[^\"'\s<>]*", t)))[:6])
