"""Muhyi ad-Din Al-Kurdi: copies at archive.org that stay, compared with Midad's (whose links end after 7 days)."""
import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
def get(u, rng=None, n=None, quiet=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"Range": rng} if rng else {}))), timeout=60); return r, (r.read(n) if n else r.read())
    except Exception as e:
        if not quiet: print("  !", u[:160], e)
        return None, b""
Q = json.load(open("data/qpc_words.json")); LET = [sum(1 for a in s for w in a for c in w if "\u0621" <= c <= "\u064A") for s in Q]
M = {}
for s in (1, 2, 5, 9, 12, 18, 24, 36, 55, 67, 78, 93, 112, 114):
    r, b = get(f"https://midad.com/recitation/{50842 + 2 * s}"); t = b.decode("utf-8", "replace"); u = re.search(r"https?://[^\"'\s<>]+?/(\d+)/(\d{3})\.mp3[^\"'\s<>]*", t)
    if u:
        r1, _ = get(u[0].replace("&amp;", "&"), "bytes=0-99", 100, True); z = int((r1.headers.get("Content-Range") or "0/0").split("/")[1]) if r1 else 0; M[s] = (z, int(u[1])); 
print("midad (bytes, kbps folder):", M, {s: round(z * 8 / 1000 / k, 1) for s, (z, k) in M.items() if k in (32, 48, 56, 64, 96, 128, 192)})
r, b = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode([("q", '(الكردي AND (محيي OR محي OR محيى OR محى OR الحسن)) AND mediatype:audio'), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "item_size"), ("rows", "60"), ("output", "json")]))
D = [(d["identifier"], str(d.get("title"))[:110], round(int(d.get("item_size") or 0) / 1e6)) for d in (json.loads(b)["response"]["docs"] if b else [])]
for d in D: print("  found", d)
for it in ["abo-alhasan-mohyy-aldeen-alkordy-128kb-114sora-islamway.com", "alfirdwsiy2018_gmail_002_20iiiiiiiiiiiiiiiiiiiiiiii"] + [d[0] for d in D if re.search("rajeh|kurdi|kordi|kordy", d[0], re.I)][:4]:
    r, b = get(f"https://archive.org/metadata/{it}")
    if not b: continue
    j = json.loads(b); F = [f for f in j.get("files", []) if f["name"].lower().endswith(".mp3")]; print("==", it, j.get("metadata", {}).get("title"), "| mp3 files", len(F), sorted({(f["format"], f["source"]) for f in F}), "|", j.get("metadata", {}).get("uploader"))
    def sec(f):
        v = str(f.get("length") or "0")
        return sum(float(x) * 60 ** k for k, x in enumerate(reversed(v.split(":"))))
    O = [f for f in F if f["source"] == "original"] or F; print("   names", [f["name"] for f in O][:3], "...", [f["name"] for f in O][-2:]); num = {}
    for f in O:
        m = re.match(r"0*(\d{1,3})\b", f["name"]); 
        if m: num.setdefault(int(m[1]), f)
    print("   surahs", len(num), "missing", [s for s in range(1, 115) if s not in num]); print("   ", {s: (round(sec(num[s])), int(num[s]["size"]), round(int(num[s]["size"]) * 8 / 1000 / max(1, sec(num[s])))) for s in M if s in num})
    p = sorted((sec(f) / LET[s - 1]) for s, f in num.items() if 1 <= s <= 114 and LET[s - 1] > 300); med = p[len(p) // 2] if p else 1; print("   pace", round(med, 3), "odd", [(s, round(sec(f)), round(sec(f) / LET[s - 1] / med, 2)) for s, f in sorted(num.items()) if 1 <= s <= 114 and LET[s - 1] > 300 and not .72 < sec(f) / LET[s - 1] / med < 1.35], "hours", round(sum(sec(f) for f in num.values()) / 3600, 1))
    n1 = num.get(1)
    if n1:
        u = f"https://archive.org/download/{it}/" + urllib.parse.quote(n1["name"]); r, b = get(u, "bytes=0-99", 100); print("   opens:", u, r and r.status, r and r.headers.get("Access-Control-Allow-Origin"), r and r.headers.get("Content-Range"))
