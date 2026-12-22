"""Audio file of every juz of a mushaf on tilawatalharamain.com, checked against the page's own title.
  python3 scripts/juz_src.py <name>   (scripts/<name>_pages.txt: juz, page id)  -> data/<name>_src.json"""
import html, json, re, sys, time, urllib.parse, urllib.request
ORD = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر"]
def title(j):
    if j <= 10: return "الجزء " + ORD[j - 1]
    if j < 20: return "الجزء " + ("الحادي" if j == 11 else ORD[j - 11]) + " عشر"
    if j in (20, 30): return "الجزء " + ("العشرون" if j == 20 else "الثلاثون")
    return "الجزء " + ("الحادي" if j == 21 else ORD[j - 21]) + " والعشرون"
name = sys.argv[1]; out = {}
for line in open(f"scripts/{name}_pages.txt"):
    j, pid = line.split()
    for k in range(4):
        try: page = html.unescape(urllib.request.urlopen(urllib.request.Request(f"https://tilawatalharamain.com/quran/{pid}", headers={"User-Agent": "Mozilla/5.0 (Maqraati builder)"}), timeout=60).read().decode("utf-8", "replace")); break
        except Exception as e:
            if k == 3: raise
            time.sleep(4 * (k + 1))
    t = " ".join(re.sub(r"<[^>]+>", " ", re.search(r"<title[^>]*>(.*?)</title>", page, re.S)[1]).split())
    urls = re.findall(r"""["'](https?://[^"'<>\n]+?\.(?:mp3|m4a|aac|ogg))["']""", page); urls = list(dict.fromkeys(urls))
    ok = re.match(re.escape(title(int(j))) + r"(?!\s*(عشر|والعشرون))", t) is not None
    print(j, pid, "ok" if ok else "TITLE MISMATCH", "|", t[:60], "|", urls, flush=True)
    if urls: out[j] = {"pid": int(pid), "u": urllib.parse.quote(urls[0], safe=":/%?&=+~@!$,;()*'")}
json.dump(out, open(f"data/{name}_src.json", "w"), ensure_ascii=False, indent=0); print("found", len(out), "of 30; same file twice:", len(out) - len({e['u'] for e in out.values()}))
