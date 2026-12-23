"""Which surahs have an English Al-Mukhtasar video on mokhtasrmedia.com, and whether each surah page opens."""
import re, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36"}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60).read().decode("utf-8", "replace")
    except Exception as e: print("  !", u, e); return ""
t = get("https://mokhtasrmedia.com/english/")
tags = re.findall(r"<a[^>]*>", t)
dl = sorted({int(m.group(1)) for x in tags for m in [re.search(r'data-n="(\d+)"', x)] if m})
print("data-n surahs:", len(dl), dl)
links = sorted(set(re.findall(r'href="(/english/\d{3}/?)"', t)))
print("surah page links:", len(links), links[:8], links[-4:])
files = sorted({int(m) for m in re.findall(r"/english/(\d{3})_english\.(?:mp4|m4v)", t)})
print("video files:", len(files), files)
print("examples:", [x for x in tags if "data-n" in x][:3])
ok = [s for s in range(1, 115) if "_english." in get(f"https://mokhtasrmedia.com/english/{s:03d}/")]
print("pages with a video:", len(ok), ok)
