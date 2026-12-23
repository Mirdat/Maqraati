"""The English explanations of the recordings, heard by a large listener: every ayah's explanation by itself.
cap_asr.py <model> <surah,surah,...>  ->  cap/asr_<s>.json: {ayah: [[from, till, word, sure], ...]}; with cap/ocr_<s>.json there, also how many words differ from the screen"""
import json, os, re, sys, time
model, SS, sys.argv = sys.argv[1], sys.argv[2].split(","), ["cap", "-"]            # a surah, or a part of one: 2:1-60
sys.path.insert(0, "scripts"); os.makedirs("cap", exist_ok=True)
import numpy as np
from faster_whisper import WhisperModel, decode_audio
import urllib.request
SR = 16000; D = json.load(open("data/mukhtasar_en.json")); WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
PROMPT = ("Say, O Messenger, to these rejecting polytheists: Allah (may He be Exalted) is the One who created the heavens and the Earth. Indeed, the Quran was revealed to Muhammad (peace be upon him). "
          "O believers, fear Allah by complying with His commands and avoiding His prohibitions. The disbelievers of Quraysh rejected the resurrection, the Hereafter and the requital of deeds.")
t0 = time.time(); wm = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=os.cpu_count(), num_workers=1); print(model, "ready", round(time.time() - t0), "s", os.cpu_count(), "cores", flush=True)
WIN = json.load(open("scripts/cap_windows.json"))          # where each explanation is read: {surah: {ayah: [[from, till], ...]}}
if __name__ == "__main__":
    last = 0
    for spec in SS:
        s = int(spec.split(":")[0]); e = D[str(s)]; A0, A1 = map(int, spec.split(":")[1].split("-")) if ":" in spec else (1, len(e["segs"])); t0 = time.time(); out = {}; sec = 0
        if s != last:
            req = urllib.request.Request(e["u"], headers={"User-Agent": "Mozilla/5.0"}); open("/tmp/a.mp3", "wb").write(urllib.request.urlopen(req, timeout=600).read()); x = decode_audio("/tmp/a.mp3", sampling_rate=SR); last = s
        t1 = time.time()
        z = x[:len(x) // 320 * 320].reshape(-1, 320); lv = np.sqrt((z * z).mean(1)); loud = np.percentile(lv, 75)
        for a in range(A0, A1 + 1):
            L = []
            for u, v in WIN[str(s)][str(a)]:
                u0 = u; y = x[int(u0 * SR):int(v * SR)]; sec += v - u
                segs, _ = wm.transcribe(y, language="en", initial_prompt=PROMPT, condition_on_previous_text=False, word_timestamps=True, vad_filter=False, beam_size=5, temperature=[0, .2, .4], no_speech_threshold=.8)
                L += [[round(u0 + w.start, 2), round(u0 + w.end, 2), w.word.strip(), round(w.probability, 2), round(float(lv[int((u0 + w.start) * 50):max(int((u0 + w.end) * 50), int((u0 + w.start) * 50) + 1)].max(initial=0) / loud), 2)] for g in segs for w in g.words]
            out[a] = L
        json.dump(out, open(f"cap/asr_{s}{'_' + str(A0) if ':' in spec else ''}.json", "w"), ensure_ascii=False); n = sum(map(len, out.values())); t2 = time.time()
        print(f"{spec}: {sec / 60:.1f} min of explanation, {n} words, {t2 - t1:.0f}s ({sec / (t2 - t1):.1f} times faster than it is read)", flush=True)
        if os.path.exists(f"cap/ocr_{s}.json"):
            import difflib
            h = [w for a in out for q in out[a] for w in WORD.findall(q[2].lower().replace("’", "'"))]; c = [w for q in json.load(open(f"cap/ocr_{s}.json"))["scr"] for w in WORD.findall(q[2].lower().replace("’", "'"))]
            M = difflib.SequenceMatcher(None, c, h, autojunk=False); bad = [(o, " ".join(c[i1:i2]), "|", " ".join(h[j1:j2])) for o, i1, i2, j1, j2 in M.get_opcodes() if o != "equal"]
            err = sum(max(i2 - i1, j2 - j1) for o, i1, i2, j1, j2 in M.get_opcodes() if o != "equal"); print(f"   on the screen {len(c)} words, heard {len(h)}; different {err} ({100 * err / len(c):.1f} %)"); print("  ", [" ".join(b[1:]) for b in bad][:int(os.environ.get("SHOW") or 80)], flush=True)
