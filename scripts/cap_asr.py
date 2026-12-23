"""The English explanations of the recordings, heard by a large listener: every ayah's explanation by itself.
cap_asr.py <model> <surah,surah,...>  ->  cap/asr_<s>.json: {ayah: [[from, till, word, sure], ...]}; with cap/ocr_<s>.json there, also how many words differ from the screen"""
import json, os, re, sys, time
model, SS, sys.argv = sys.argv[1], list(map(int, sys.argv[2].split(","))), ["cap", "-"]
sys.path.insert(0, "scripts"); os.makedirs("cap", exist_ok=True)
import numpy as np
from faster_whisper import WhisperModel, decode_audio
import urllib.request
SR = 16000; D = json.load(open("data/mukhtasar_en.json")); WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
PROMPT = ("Say, O Messenger, to these rejecting polytheists: Allah (may He be Exalted) is the One who created the heavens and the Earth. Indeed, the Quran was revealed to Muhammad (peace be upon him). "
          "O believers, fear Allah by complying with His commands and avoiding His prohibitions. The disbelievers of Quraysh rejected the resurrection, the Hereafter and the requital of deeds.")
t0 = time.time(); wm = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=os.cpu_count(), num_workers=1); print(model, "ready", round(time.time() - t0), "s", os.cpu_count(), "cores", flush=True)
def parts(e, a):
    """where an ayah's explanation is read: [(from, till), ...]"""
    i = a - 1; st, en = e["segs"][i]; x = e["x"][i]; j = (e.get("j") or {}).get(str(a)); P = []
    r = (e.get("r") or [None] * len(e["segs"]))[i]
    if r:                                         # an explanation between two parts of the recitation
        for (t, k), (t2, _) in zip(r, r[1:]):
            if k < 0 and t2 - t > 2 and not (j and j[0] - 3 < t < j[1]): P.append((t, t2 - .1))
    if j and not (st < j[1] < x): P += [(j[0], j[0]), (j[1], en)] if j[1] < st or j[1] > x else []
    elif en - x > .5: P.append((x, en))
    return [(u, v) for u, v in P if v - u > .4]
if __name__ == "__main__":
    for s in SS:
        e = D[str(s)]; t0 = time.time(); req = urllib.request.Request(e["u"], headers={"User-Agent": "Mozilla/5.0"}); open("/tmp/a.mp3", "wb").write(urllib.request.urlopen(req, timeout=600).read()); x = decode_audio("/tmp/a.mp3", sampling_rate=SR); t1 = time.time(); out = {}; sec = 0
        for a in range(1, len(e["segs"]) + 1):
            L = []
            for u, v in parts(e, a):
                u0 = max(0, u - .15); y = x[int(u0 * SR):int(v * SR)]; sec += v - u
                segs, _ = wm.transcribe(y, language="en", initial_prompt=PROMPT, condition_on_previous_text=False, word_timestamps=True, vad_filter=False, beam_size=5, temperature=[0, .2, .4], no_speech_threshold=.8)
                L += [[round(u0 + w.start, 2), round(u0 + w.end, 2), w.word.strip(), round(w.probability, 2)] for g in segs for w in g.words]
            out[a] = L
        json.dump(out, open(f"cap/asr_{s}.json", "w"), ensure_ascii=False); n = sum(map(len, out.values())); t2 = time.time()
        print(f"{s}: {sec / 60:.1f} min of explanation, {n} words, {t2 - t1:.0f}s ({sec / (t2 - t1):.1f} times faster than it is read)", flush=True)
        if os.path.exists(f"cap/ocr_{s}.json"):
            import difflib
            h = [w for a in out for q in out[a] for w in WORD.findall(q[2].lower().replace("’", "'"))]; c = [w for q in json.load(open(f"cap/ocr_{s}.json"))["scr"] for w in WORD.findall(q[2].lower().replace("’", "'"))]
            M = difflib.SequenceMatcher(None, c, h, autojunk=False); bad = [(o, " ".join(c[i1:i2]), "|", " ".join(h[j1:j2])) for o, i1, i2, j1, j2 in M.get_opcodes() if o != "equal"]
            err = sum(max(i2 - i1, j2 - j1) for o, i1, i2, j1, j2 in M.get_opcodes() if o != "equal"); print(f"   on the screen {len(c)} words, heard {len(h)}; different {err} ({100 * err / len(c):.1f} %)"); print("  ", [" ".join(b[1:]) for b in bad][:int(os.environ.get("SHOW") or 80)], flush=True)
