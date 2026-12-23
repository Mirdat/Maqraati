"""Are the 12 surahs that mp3quran does not list for Khalid bin Ali Al-Ghamdi his? A speaker model (ECAPA, VoxCeleb) on many 8 s pieces of every file,
next to the voices of other imams."""
import json, sys, urllib.request
sys.argv = ["khalid", "-"]
import numpy as np, subprocess, tempfile, torch
from speechbrain.inference.speaker import EncoderClassifier
from concurrent.futures import ThreadPoolExecutor
m = EncoderClassifier.from_hparams("speechbrain/spkrec-ecapa-voxceleb", savedir="/tmp/ecapa"); SR = 16000; NL = [38, 44, 48, 56, 72, 74, 78, 79, 81, 84, 96, 100]
def part(u, frm=0, n=2_400_000):
    try: b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes={frm}-{frm + n}"}), timeout=120).read()
    except Exception as e: print("!", u, e); return np.zeros(0, np.float32)
    with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
        f.write(b); f.flush(); return np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "quiet", "-i", f.name, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).copy()
@torch.inference_mode()
def emb(x, k=10):
    L = 8 * SR; x = x[2 * SR:]
    if len(x) < 3 * SR: return None
    st = np.linspace(0, max(0, len(x) - L), k if len(x) > L else 1).astype(int); E = [m.encode_batch(torch.from_numpy(x[a:a + L]).unsqueeze(0))[0, 0].numpy() for a in st]; E = np.array(E); return E / np.linalg.norm(E, axis=1, keepdims=True)
G = "https://cdn.mp3quran.net/audio/khalid-ghamdi/r1/%03d.mp3"
with ThreadPoolExecutor(6) as ex: X = dict(zip(range(1, 115), ex.map(lambda s: part(G % s), range(1, 115))))
E = {s: emb(x) for s, x in X.items()}; E = {s: e for s, e in E.items() if e is not None}; C = {s: e.mean(0) / np.linalg.norm(e.mean(0)) for s, e in E.items()}
L = [s for s in C if s not in NL]
def to_rest(s): r = np.array([C[t] for t in L if t != s]); return float(np.median(r @ C[s]))
R = {s: round(to_rest(s), 3) for s in C}
print("LISTED: likeness to his other surahs, percentiles 0/5/25/50:", np.percentile([R[s] for s in L], [0, 5, 25, 50]).round(3), "lowest", sorted((R[s], s) for s in L)[:12]); print("NOT LISTED:", {s: R[s] for s in NL if s in R}); A = np.array([C[s] for s in NL if s in C]); print("NOT LISTED among themselves:", np.round(np.median((A @ A.T)[np.triu_indices(len(A), 1)]), 3)); print("which listed surahs are nearest to each:", {s: [(t, round(float(C[t] @ C[s]), 2)) for t in sorted(L, key=lambda t: -C[t] @ C[s])[:4]] for s in NL if s in C})
O = {"saad ghamdi": "https://cdn.mp3quran.net/audio/saad-ghamdi/r1/%03d.mp3", "bandar": "https://cdn.mp3quran.net/audio/bandar-baleela/r1/%03d.mp3", "talib": "https://media.way2quran.com/ahmed-bin-talib-hamid/hafs-an-asim/%03d.mp3", "usama": "https://media.way2quran.com/osama-muhammad-abu-zaid/hafs-an-asim/%03d.mp3", "mustafa": "https://cdn.mp3quran.net/audio/mustafa-ismail/r1/%03d.mp3", "burhaji": "https://archive.org/download/HaramainBurhaji/%03d.mp3", "shaheen": "https://cdn.mp3quran.net/audio/ahmad-shaheen/r1/%03d.mp3"}
j = json.load(urllib.request.urlopen(urllib.request.Request("https://mp3quran.net/api/v3/reciters?language=ar", headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["reciters"]
W = ("المعيقلي", "السديس", "الشريم", "الجهني", "الدوسري", "البدير", "القاسم", "الحذيفي", "الثبيتي", "المهنا", "آل طالب", "خياط", "غزاوي", "الغزاوي", "كيال", "البعيجان", "العجمي", "القحطاني", "الجليل", "القطامي", "أبكر", "الشاطري", "المنشاوي", "الطبلاوي", "العفاسي", "الكندري", "العوسي", "الزين", "الغامدي", "الأخضر", "جابر", "الرفاعي", "عبدالرحمن العوسي", "بصفر", "اللحيدان", "المطرود", "التركي", "الحواشي", "الدلامي", "الشهراني")
for r in j:
    for q in r["moshaf"][:1]:
        if any(k in r["name"] for k in W) and "khalid-ghamdi" not in q["server"]: O[r["name"]] = q["server"] + "%03d.mp3"
print(len(O), "other voices"); V = {}
def voice(kv):
    n, p = kv; out = []
    for s in (56, 78, 36, 18, 67):
        x = part(p % s, 0, 900_000)
        if len(x) > 20 * SR: out.append(x)
        if len(out) == 3: break
    return n, out
with ThreadPoolExecutor(6) as ex: XO = list(ex.map(voice, O.items()))
for n, xs in XO:
    es = [e for e in (emb(x, 5) for x in xs) if e is not None]
    if es: v = np.concatenate(es).mean(0); V[n] = v / np.linalg.norm(v)
base = np.mean([C[s] for s in L], 0); base /= np.linalg.norm(base); print("OTHERS' likeness to him:", sorted(((round(float(v @ base), 2), n) for n, v in V.items()), reverse=True)[:12])
for s in NL + [46, 18, 17, 62, 64, 89, 2, 21, 68]:
    if s in C: print(f"SURAH {s}: to him {float(C[s] @ base):.2f}; nearest others", sorted(((round(float(v @ C[s]), 2), n) for n, v in V.items()), reverse=True)[:4], flush=True)
