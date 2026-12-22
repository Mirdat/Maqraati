"""Find the audio file of every surah of one mushaf on tilawatalharamain.com.
  python3 scripts/haramain_src.py <name> <collection id> [<fallback page ids file>]  -> data/<name>_src.json
Each surah page is opened, its surah is read from the page itself (the name after "سورة"), and the audio link
on the page is kept, so a wrong page id can never put one surah's audio under another surah."""
import collections, html, json, re, sys, time, urllib.parse, urllib.request

NAME, COLL = sys.argv[1], sys.argv[2]
FALLBACK = sys.argv[3] if len(sys.argv) > 3 else None
Q = json.load(open("quran.json"))
UA = {"User-Agent": "Mozilla/5.0 (Maqraati builder)"}

def get(url):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")
        except Exception as e:
            if k == 3: raise
            time.sleep(3 * (k + 1))

def norm(t):
    t = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u0640]", "", t)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ٱ", "ا"), ("ء", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")): t = t.replace(a, b)
    return re.sub(r"[^\u0621-\u064A]", "", t)
NAMES = {norm(x[0]): i + 1 for i, x in enumerate(Q["s"])}
for alias, s in (("الانشراح", 94), ("اللهب", 111), ("براءه", 9), ("بنياسرائيل", 17), ("المومن", 40), ("حمالسجده", 41), ("القتال", 47), ("الدهر", 76), ("سبا", 34), ("النبا", 78)):
    NAMES[norm(alias)] = s

def surah_of(page):
    for tag in ("title", "h1"):   # the page's own heading first: lists of other surahs come later on the page
        m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", page, re.S)
        if m:
            v = votes_in(re.sub(r"<[^>]+>", " ", m.group(1)))
            if v: return v.most_common(1)[0][0]
    v = votes_in(page)
    return v.most_common(1)[0][0] if v else None

def votes_in(text):
    votes = collections.Counter()
    for m in re.finditer(r"سورة\s+([^|<>\"'\n\-–—(),:]{1,30})", html.unescape(text)):
        frag = m.group(1).strip(); words = frag.split()
        for k in (2, 1):   # "آل عمران" has two words
            if len(words) >= k and norm("".join(words[:k])) in NAMES: votes[NAMES[norm("".join(words[:k]))]] += 1; break
    return votes

def audio_of(page):
    urls = re.findall(r"https?://[^\s\"'<>]+?\.(?:mp3|m4a|aac|ogg)\b", html.unescape(page))
    if not urls: urls = [u for _, u in re.findall(r"""(["'])(https?://[^"'<>\n]+?\.(?:mp3|m4a|aac|ogg))\1""", html.unescape(page))]   # a link with a space in it
    urls = [urllib.parse.quote(u, safe=":/%?&=+~@!$,;()*'") for u in urls]       # Arabic digits, spaces
    urls = [u for u in urls if "smart-fingers" in u or "altilawat" in u or "/uploads/" in u] or urls
    return collections.Counter(urls).most_common(1)[0][0] if urls else None

ids, trusted = [], set()
expect = {}
if FALLBACK:   # page ids already read from the collection's list
    for line in open(FALLBACK):
        if line.split(): ids.append(line.split()[1]); trusted.add(line.split()[1]); expect[line.split()[1]] = int(line.split()[0])
try:
    listing = get(f"https://tilawatalharamain.com/quran/c/{COLL}")
    found = list(dict.fromkeys(re.findall(r"/(?:quran|q)/(\d{3,6})\b", listing)))
    print("listing:", len(found), "pages,", len(set(found) - trusted), "not in the fallback list", flush=True)
    ids += [p for p in found if p not in ids]
except Exception as e: print("listing failed:", e, flush=True)
out, seen = {}, collections.defaultdict(list)
for pid in ids:
    try: page = get(f"https://tilawatalharamain.com/quran/{pid}")
    except Exception as e: print(pid, "failed", e, flush=True); continue
    s, u = surah_of(page), audio_of(page)
    if not s or not u: print(pid, "no surah or no audio", s, u, flush=True); continue
    inc = f"/quran/c/{COLL}" in page
    if pid not in trusted and not inc: continue                     # another reciter's page linked from the list
    if pid in trusted and not inc: print(pid, "page does not link back to collection", COLL, flush=True)
    if pid in expect and expect[pid] != s: print(pid, "MISMATCH: the list says surah", expect[pid], "but the page is surah", s, flush=True)
    seen[s].append(pid)
    if str(s) not in out: out[str(s)] = {"pid": int(pid), "u": u}
    print(s, Q["s"][s - 1][0], pid, u, flush=True)
missing = [s for s in range(1, 115) if str(s) not in out]
dups = {s: v for s, v in seen.items() if len(v) > 1}
print("found", len(out), "surahs; missing", missing, "; more than one page:", dups, flush=True)
json.dump(out, open(f"data/{NAME}_src.json", "w"), ensure_ascii=False, indent=0)
