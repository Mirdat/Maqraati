"""The Arabic Al-Mukhtasar: QuranEnc's text (its terms allow it to be shown elsewhere with its name and version) against surahpedia.com's 7th edition, on some ayahs."""
import json, re, sys, time, urllib.request, html
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Accept-Language": "ar"}
def get(u):
    for k in range(3):
        try: r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60); return r.read().decode("utf-8", "replace")
        except Exception as e: err = e; time.sleep(3)
    print("TX !", u, str(err)[:120]); return ""
N = [len(s) for s in json.load(open("data/qpc_words.json"))]
def nid(s, a): return sum(N[:s - 1]) + a
t = get("https://quranenc.com/api/v1/translations/list"); 
try: print("TX list", [(x["key"], x["title"][:80], x.get("version"), x.get("last_update")) for x in json.loads(t)["translations"] if "mokhtasar" in x["key"] and re.search("arab|engl", x["key"])])
except Exception as e: print("TX list ?", str(e), t[:200])
t = get("https://quranenc.com/ar/browse/arabic_mokhtasar"); print("TX page", re.findall(r"<title>([^<]*)", t)[:1], [re.sub(r"\s+", " ", x)[:200] for x in re.findall(r">([^<>]*(?:إصدار|الطبعة|V1|version|تاريخ)[^<>]*)<", t)][:10])
t = get("https://quranenc.com/ar/home/terms"); s = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)); s = re.sub(r"\s+", " ", s); i = s.find("شروط"); print("TX terms", len(s), s[max(0, i):i + 1500])
def quranenc(s, a):
    j = json.loads(get(f"https://quranenc.com/api/v1/translation/aya/arabic_mokhtasar/{s}/{a}") or "{}").get("result", {}); return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", j.get("translation") or "")).strip(), j.get("footnotes")
def pedia(s, a):
    t = get(f"https://surahpedia.com/ar/projects/33/{nid(s, a)}"); t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S); return t
t = pedia(2, 255); i = t.find("المعبود"); print("TX html around", re.sub(r"\s+", " ", t[max(0, i - 900):i + 500]))
import difflib
for s, a in ((1, 5), (2, 3), (2, 255), (3, 7), (4, 34), (5, 6), (9, 60), (12, 24), (18, 17), (24, 31), (24, 35), (36, 1), (49, 12), (57, 4), (67, 1), (78, 31), (93, 7), (112, 1)):
    q, fn = quranenc(s, a); p = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", pedia(s, a)))); k = q[:18]; j = p.find(k); L = lambda x: re.sub(r"[^\u0621-\u064A ]", "", x)
    x, y = L(q).split(), L(p[j:j + len(q) + 60]).split() if j >= 0 else []; r = difflib.SequenceMatcher(None, x, y, autojunk=False).ratio() if y else 0; print("TX", s, a, len(q), "found" if j >= 0 else "NOT FOUND", round(r, 3), "| foot:", str(fn)[:60]); 
    if r < .97: print("TX    Q:", q[:260]); print("TX    P:", (p[j:j + 260] if j >= 0 else p[-900:-500]))
