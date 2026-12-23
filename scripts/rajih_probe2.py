"""archive.org's copy of Karim Rajih (Hafs): its files, and whether it is the recording that Midad has; and which surahs Khalid Al-Ghamdi has where."""
import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u, rng=None, n=None, quiet=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e:
        if not quiet: print("  !", u[:160], e)
        return None, b""
for it in ("muhammad-karim-rajeh_hefs", "muhammad-karim-rajeh_khalad"):
    r, b = get(f"https://archive.org/metadata/{it}"); j = json.loads(b); m = j["metadata"]; print("==", it, {k: str(m.get(k))[:300] for k in ("title", "creator", "description", "licenseurl", "uploader", "addeddate", "subject")})
    F = [f for f in j["files"] if f["name"].lower().endswith((".mp3", ".ogg", ".m4a"))]; print("   files", len(j["files"]), "sound", len(F), "formats", sorted({(f["format"], f["source"]) for f in F}))
    for f in F: print("    ", f["name"], "|", f["format"], f["source"], "|", f.get("length"), "|", f.get("size"), "|", f.get("bitrate"), "|", str(f.get("title"))[:40])
print("== midad sizes (64 kbps)")
for s in (1, 2, 12, 18, 24, 36, 55, 67, 78, 93, 112, 114):
    r, b = get(f"https://midad.com/recitation/{52668 + 2 * (s - 1)}"); t = b.decode("utf-8", "replace"); m = re.findall(r"https?://[^\"'\s<>]+?/(\d{3})\.mp3[^\"'\s<>]*", t); u = re.search(r"https?://[^\"'\s<>]+?\.mp3[^\"'\s<>]*", t)
    if u:
        r1, _ = get(u[0].replace("&amp;", "&"), "bytes=0-99", 100, True); z = int((r1.headers.get("Content-Range") or "0/0").split("/")[1]) if r1 else 0; print("  ", s, m[:1], z, "bytes,", round(z * 8 / 64000, 1), "s")
r, b = get("https://mp3quran.net/api/v3/reciters?language=ar"); print("== mp3quran khalid ghamdi", [(m["surah_list"]) for x in json.loads(b)["reciters"] for m in x["moshaf"] if m["id"] == 226])
