"""The Arabic text of Al-Mukhtasar, 7th edition, as the Tafsir Center shows it at surahpedia.com/ar/projects/33/<number of the ayah in the Quran>.
  pedia.py look <s:a> ...      how a page is made
  pedia.py get <from> <till>   the ayahs' texts -> txt/<from>.json (kept as a build file only, not in the repository)"""
import html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
N = [len(s) for s in json.load(open("data/qpc_words.json"))]; H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36 (Maqraati, a personal memorisation app)", "Accept-Language": "ar"}
def nid(s, a): return sum(N[:s - 1]) + a
def get(u, ajax=False):
    for k in range(5 if "projects/33" in u else 1):
        try: r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"} if ajax else {}))), timeout=60); return r.headers.get("Content-Type"), r.read().decode("utf-8", "replace")
        except Exception as e: err = e; time.sleep(4 * (k + 1))
    return "failed", str(err)
if sys.argv[1] == "look":
    for q in sys.argv[2:]:
        s, a = map(int, q.split(":")); u = f"https://surahpedia.com/ar/projects/33/{nid(s, a)}"
        c, t = get(u, True); print("PE ajax", q, c, len(t), re.sub(r"\s+", " ", t)[:1200])
        c, t = get(u); b = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", t, flags=re.S); i = b.find('id="modal-title"'); j = b.find("scrollHandler()"); print("PE html", q, c, len(t), re.sub(r"\s+", " ", b[j:j + 3000]))
if sys.argv[1] == "get":
    a, b = int(sys.argv[2]), int(sys.argv[3]); out = {}; os.makedirs("txt", exist_ok=True); t0 = time.time()
    def one(i):
        c, t = get(f"https://surahpedia.com/ar/projects/33/{i}", True); time.sleep(.25)
        try: j = json.loads(t); h = j["html"]
        except Exception: return i, None
        d = re.findall(r'<div class="text-gray-500 min-h-\[500px\][^"]*">(.*?)</div>', h, re.S); v = re.search(r"font-hafs[^>]*>(.*?)</div>", h, re.S)
        clean = lambda x: re.sub(r"[ \t\r\f]+", " ", html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>", "\n", x)))).strip()
        return i, {"t": j.get("title"), "x": [clean(x) for x in d], "tags": sorted(set(re.findall(r"<(\w+)", " ".join(d)))), "v": clean(v[1]) if v else None}
    with ThreadPoolExecutor(3) as ex:                      # gently: three at a time, with a pause after each
        for k, (i, r) in enumerate(ex.map(one, range(a, b + 1))):
            out[i] = r
            if k % 500 == 0: print("PE", k, f"{time.time() - t0:.0f}s", r and r["t"], flush=True)
    json.dump(out, open(f"txt/{a}.json", "w"), ensure_ascii=False); bad = [i for i, r in out.items() if not r or len(r["x"]) != 1 or not r["x"][0]]
    print("PE done", len(out), "in", f"{time.time() - t0:.0f}s", "| without a text", len(bad), bad[:30], "| tags", sorted({q for r in out.values() if r for q in r["tags"]}), "| letters", sum(len(x) for r in out.values() if r for x in r["x"]))
