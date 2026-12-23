"""A Brief Explanation of the Glorious Quran (archive.org): is this the English text that is read in the recordings?"""
import json, re, urllib.request, urllib.parse
H = {"User-Agent": "Mozilla/5.0"}; ID = "a-brief-explanation-of-the-glorious-quran-e-1.pdf"
def get(u, n=None): r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=180); return r.read(n) if n else r.read()
m = json.loads(get(f"https://archive.org/metadata/{ID}")); print({k: m["metadata"].get(k) for k in ("title", "creator", "date", "publicdate", "description", "licenseurl", "ocr", "language")})
for f in m["files"]: print("  ", f["name"], f.get("format"), f.get("size"))
n = next((f["name"] for f in m["files"] if f["name"].endswith("_djvu.txt")), None)
if n:
    t = get(f"https://archive.org/download/{ID}/{urllib.parse.quote(n)}").decode("utf-8", "replace"); print(len(t)); t1 = re.sub(r"\s+", " ", t); print("BEGIN", t1[:1500])
    for q in ("age of puberty", "elderly women", "assembly of jinn", "various lawful wealth", "day of resurrection comes. On that day", "disconnected letters", "full-bosomed", "full-bossomed", "What I worship"):
        for x in list(re.finditer(re.escape(q), t1, re.I))[:2]: print(f"--{q}:", t1[max(0, x.start() - 260):x.end() + 330])
