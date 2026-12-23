"""What is said in short pieces of the Arabic Mukhtasar: clips_ar.py <model> <part>/<parts>   (scripts/clips.json: [name, address, first byte, last byte])"""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8", cpu_threads=os.cpu_count()); i, n = map(int, sys.argv[2].split("/")); t0 = time.time()
for k, u, a, b in json.load(open("scripts/clips.json"))[i::n]:
    for q in range(4):
        try: raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes={a}-{b}"}), timeout=120).read(); break
        except Exception as e: print(k, repr(e)[:120]); time.sleep(4)
    if len(raw) > 4 * (b - a): raw = raw[a:b]
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", "pipe:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], input=raw, capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    g, _ = m.transcribe(y, language="ar", beam_size=5, condition_on_previous_text=False, initial_prompt="المختصر في تفسير القرآن الكريم. ولما ذكر الله ذلك بيّن حال المؤمنين فقال:"); print("CLIP", k, f"{len(y) / 16000:.1f}s", " ".join(q.text.strip() for q in g), f"({time.time() - t0:.0f}s)", flush=True)
