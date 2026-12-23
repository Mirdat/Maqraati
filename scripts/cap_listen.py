"""What is said between two moments of a recording: cap_listen.py <model> <surah>:<from>-<till> ...   words with their times, and how loud it is every tenth of a second"""
import json, os, sys, urllib.request
import numpy as np
from faster_whisper import WhisperModel, decode_audio
D = json.load(open("data/mukhtasar_en.json")); m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8", cpu_threads=os.cpu_count()); X = {}
P = "Say, O Messenger, to these rejecting polytheists: Allah (may He be Exalted) is the One who created the heavens and the Earth. Indeed, the Quran was revealed to Muhammad (peace be upon him)."
for r in sys.argv[2:]:
    s, t = r.split(":"); a, b = map(float, t.split("-"))
    if s not in X: open("/tmp/a.mp3", "wb").write(urllib.request.urlopen(urllib.request.Request(D[s]["u"], headers={"User-Agent": "Mozilla/5.0"}), timeout=600).read()); X[s] = decode_audio("/tmp/a.mp3", sampling_rate=16000)
    y = X[s][int(a * 16000):int(b * 16000)]; g, _ = m.transcribe(y, language="en", initial_prompt=P, word_timestamps=True, beam_size=5, condition_on_previous_text=False); print("LISTEN", r, " ".join(f"{w.word.strip()}@{a + w.start:.2f}" for q in g for w in q.words))
    z = y[:len(y) // 1600 * 1600].reshape(-1, 1600); lv = np.sqrt((z * z).mean(1)); k = np.percentile(lv, 85) or 1; print("   loud:", "".join(str(min(9, int(9 * v / k))) for v in lv), flush=True)
