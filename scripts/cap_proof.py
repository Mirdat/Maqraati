"""Proofreads the explanations that were written down by listening: a language model reads each one next to the older edition of the same explanation and mends words that were misheard.
cap_proof.py <gguf repo> <file> <surah or surah:a-b,...>   prints, for each ayah, only the places it would change: PROOF s:a | before [heard => mended] after"""
import difflib, json, os, re, sys, time, urllib.request
repo, fn, SS = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
from huggingface_hub import hf_hub_download
from llama_cpp import Llama
t0 = time.time(); path = hf_hub_download(repo, fn); m = Llama(path, n_ctx=4096, n_threads=os.cpu_count(), n_batch=512, verbose=False); print("model ready", round(time.time() - t0), "s", flush=True)
SYS = ("You proofread transcripts of an English commentary on the Quran (Al-Mukhtasar). The transcript was made by a speech recognizer from a recording, so some words are misheard: a similar sounding wrong word was written "
       "(gods for guards, cough for calf, knights for nights, diary for dowry, profit for prophet). An older edition of the same explanation is given for reference; it is worded differently, use it only to understand the meaning and the names. "
       "Return the transcript with the misheard words corrected and the punctuation repaired where a sentence was cut wrongly. Do not rephrase, do not improve the style, do not add or drop anything else, keep every correct word exactly as it is. Return only the corrected transcript.")
def older(s):
    for u in (f"https://cdn.jsdelivr.net/gh/spa5k/tafsir_api@311a038bf532fa84566ca1bb2cdbeb210da3d5ed/tafsir/en-tafsir-al-mukhtasar/{s}.json", f"https://raw.githubusercontent.com/spa5k/tafsir_api/311a038bf532fa84566ca1bb2cdbeb210da3d5ed/tafsir/en-tafsir-al-mukhtasar/{s}.json"):
        try: return {int(x["ayah"]): re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x["text"])).strip() for x in json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["ayahs"]}
        except Exception as e: print("!", u, e)
    return {}
last = None; n = 0; t1 = time.time()
for spec in SS:
    s = int(spec.split(":")[0]); C = json.load(open(f"{os.environ.get('CAP') or 'data/cap/mukhtasar_en/'}{s}.json")); A = sorted(map(int, C["a"])); lo, hi = map(int, spec.split(":")[1].split("-")) if ":" in spec else (1, 999)
    if s != last: OLD = older(s); last = s
    for a in A:
        if not lo <= a <= hi: continue
        W = [C["w"][k] for k in C["a"][str(a)][1]]
        if not W: continue
        t = " ".join(W); n += len(W)
        r = m.create_chat_completion([{"role": "system", "content": SYS}, {"role": "user", "content": f"Older edition:\n{OLD.get(a, '')[:2500]}\n\nTranscript:\n{t}"}], temperature=0, max_tokens=int(len(W) * 2) + 60)
        o = re.sub(r"(?s)<think>.*?</think>", "", r["choices"][0]["message"]["content"]).strip(); o = re.sub(r"^(Corrected )?[Tt]ranscript:\s*", "", o); V = o.replace("**", "").split()
        k = lambda w: re.sub(r"[’‘]", "'", w)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [k(w) for w in W], [k(w) for w in V], autojunk=False).get_opcodes():
            if op != "equal": print(f"PROOF {s}:{a} | {' '.join(W[max(0, i1 - 4):i1])} [{' '.join(W[i1:i2])} => {' '.join(V[j1:j2])}] {' '.join(W[i2:i2 + 3])}")
        sys.stdout.flush()
print(n, "words,", round(time.time() - t1), "s")
