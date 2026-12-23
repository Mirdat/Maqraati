"""The sound files of items at archive.org: names, lengths, sizes, and whether a browser may read parts of them.   python3 scripts/ia_files.py <item> ..."""
import json, re, sys, urllib.parse, urllib.request
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/Maqraati/"}
Q = json.load(open("data/qpc_words.json")); LET = [sum(1 for a in s for w in a for c in w if "\u0621" <= c <= "\u064A") for s in Q]
def sec(f):
    v = str(f.get("length") or "0"); return sum(float(x) * 60 ** k for k, x in enumerate(reversed(v.split(":"))))
for it in sys.argv[1:]:
    try: j = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://archive.org/metadata/{it}", headers=H), timeout=90).read())
    except Exception as e: print("IA !", it, e); continue
    m = j.get("metadata", {}); F = [f for f in j.get("files", []) if f["name"].lower().endswith((".mp3", ".m4a", ".ogg"))]; O = [f for f in F if f["source"] == "original"] or F
    print("IA ==", it, "|", str(m.get("title"))[:140], "| by", m.get("uploader"), m.get("addeddate"), "| sound files", len(F), "originals", len(O), sorted({(f["format"], f["source"]) for f in F}), "| licence", m.get("licenseurl"), "|", re.sub(r"<[^>]+>|\s+", " ", str(m.get("description")))[:260])
    num = {}
    for f in O:
        k = re.search(r"(?<!\d)0*(\d{1,3})(?!\d)", f["name"]); 
        if k: num.setdefault(int(k[1]), f)
    print("IA    names", [f["name"] for f in O][:4], "...", [f["name"] for f in O][-3:]); print("IA    numbers", len(num), "missing", [s for s in range(1, 115) if s not in num][:20])
    p = sorted(sec(f) / LET[s - 1] for s, f in num.items() if 1 <= s <= 114 and LET[s - 1] > 300 and sec(f)); med = p[len(p) // 2] if p else 1
    print("IA    kbps", sorted({round(int(f["size"]) * 8 / 1000 / max(1, sec(f)) / 8) * 8 for f in num.values() if sec(f)}), "hours", round(sum(sec(f) for f in num.values()) / 3600, 1), "pace", round(med, 3), "odd", [(s, round(sec(f)), round(sec(f) / LET[s - 1] / med, 2)) for s, f in sorted(num.items()) if 1 <= s <= 114 and LET[s - 1] > 300 and not .75 < sec(f) / LET[s - 1] / med < 1.3])
    print("IA    lengths", {s: round(sec(num[s]), 1) for s in (1, 2, 12, 18, 36, 55, 67, 78, 112, 114) if s in num})
    if 1 in num:
        u = f"https://archive.org/download/{it}/" + urllib.parse.quote(num[1]["name"])
        try: r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, Range="bytes=0-99")), timeout=60); print("IA    opens", u, r.status, r.headers.get("Access-Control-Allow-Origin"), r.headers.get("Content-Range"))
        except Exception as e: print("IA    does not open", u, e)
