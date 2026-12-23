"""The collections at surahpedia.com: number, name; and what some of them have for the ayahs that the reader introduces with a sentence of his own."""
import html, json, re, sys, time, urllib.request
sys.argv = ["x", "none"]; exec(open("scripts/pedia.py").read().split('if sys.argv[1] == "look"')[0])
L = {}
for i in range(1, 61):
    c, t = get(f"https://surahpedia.com/ar/projects/{i}") if True else None
    m = re.findall(r"<title>([^<]*)", t); d = re.search(r'name="description" content="([^"]*)', t)
    if m and c != "failed": L[i] = m[0].strip(); print("PL", i, re.sub(r"\s+", " ", html.unescape(m[0]))[:120], "|", re.sub(r"\s+", " ", html.unescape(d[1]))[:200] if d else "", flush=True)
    time.sleep(.4)
