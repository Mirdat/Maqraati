"""The Arabic text of Al-Mukhtasar, 7th edition, as the Tafsir Center shows it at surahpedia.com/ar/projects/33/<number of the ayah in the Quran>.
  pedia.py look <s:a> ...      how a page is made
  pedia.py get <from> <till>   the ayahs' texts -> txt/<from>.json (kept as a build file only, not in the repository)"""
import html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
N = [len(s) for s in json.load(open("data/qpc_words.json"))]; H = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36 (Maqraati, a personal memorisation app)", "Accept-Language": "ar"}
def nid(s, a): return sum(N[:s - 1]) + a
def get(u, ajax=False):
    for k in range(5):
        try: r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(H, **({"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"} if ajax else {}))), timeout=60); return r.headers.get("Content-Type"), r.read().decode("utf-8", "replace")
        except Exception as e: err = e; time.sleep(4 * (k + 1))
    return "failed", str(err)
if sys.argv[1] == "look":
    for q in sys.argv[2:]:
        s, a = map(int, q.split(":")); u = f"https://surahpedia.com/ar/projects/33/{nid(s, a)}"
        c, t = get(u, True); print("PE ajax", q, c, len(t), re.sub(r"\s+", " ", t)[:1200])
        c, t = get(u); b = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", t, flags=re.S); i = b.find('id="modal-title"'); j = b.find("scrollHandler()"); print("PE html", q, c, len(t), re.sub(r"\s+", " ", b[j:j + 3000]))
