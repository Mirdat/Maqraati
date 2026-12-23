"""Khalid bin Ali Al-Ghamdi: way2quran's and mp3quran's file of every surah side by side (kbps, length, seconds per letter)."""
import json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.argv = [sys.argv[0], ""]
exec(open("scripts/hostcheck.py").read().split("D = json.load")[0])
Q = json.load(open("data/qpc_words.json")); LET = [sum(1 for a in s for w in a for c in w if "\u0621" <= c <= "\u064A") for s in Q]
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36", "Origin": "https://mirdat.github.io", "Referer": "https://mirdat.github.io/"}
def one(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=dict(UA, Range="bytes=0-600000")), timeout=60); d = r.read(600001); cr = r.headers.get("Content-Range") or ""; size = int(cr.split("/")[-1]) if "/" in cr else len(d)
        i = info(d); br = int(i[0].split("(")[1].split(",")[0]) if "(" in i[0] else 0; return br, round(size * 8 / 1000 / br) if br else 0, size, r.headers.get("Last-Modified", "")[5:16]
    except Exception as e: return 0, 0, 0, str(e)[:30]
A, B = ("https://media.way2quran.com/khaled-bin-ali-al-ghamdi/hafs-an-asim/%03d.mp3", "https://cdn.mp3quran.net/audio/khalid-ghamdi/r1/%03d.mp3")
listed = {int(x) for x in "1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,39,40,41,42,43,45,46,47,49,50,51,52,53,54,55,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,73,75,76,77,80,82,83,85,86,87,88,89,90,91,92,93,94,95,97,98,99,101,102,103,104,105,106,107,108,109,110,111,112,113,114".split(",")}
with ThreadPoolExecutor(8) as ex: a, b = list(ex.map(one, [A % s for s in range(1, 115)])), list(ex.map(one, [B % s for s in range(1, 115)]))
for s in range(1, 115):
    x, y = a[s - 1], b[s - 1]; print(f"GH {s:3d} way2quran {x[0]:3d}k {x[1]:5d}s {x[1] / LET[s - 1]:.3f} {x[3]:12s} | mp3quran {y[0]:3d}k {y[1]:5d}s {y[1] / LET[s - 1]:.3f} {y[3]:12s} {'' if s in listed else 'NOT LISTED'} {'same length' if abs(x[1] - y[1]) <= 2 else ''}")
