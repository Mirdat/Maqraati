"""Recitations of ordinary readers with what judges said of them -> sound files and a job list for hear.js:  python3 sets.py <folder> <out.json>
  RetaSy/quranic_audio_dataset (CC BY 4.0): short ayahs by people who do not speak Arabic; sobolev210/quran-recitation-errors (MIT): learners, wrong words marked by a teacher"""
import io, json, os, random, sys, time, urllib.request
import pyarrow.parquet as pq
D, OUT = sys.argv[1:3]; os.makedirs(D, exist_ok=True); H = "https://huggingface.co/datasets/"; J = []
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=240).read()
        except Exception:
            if i == 3: raise
            time.sleep(4)
for n in range(3):
    t = pq.read_table(io.BytesIO(get(f"{H}RetaSy/quranic_audio_dataset/resolve/main/data/train-{n:05d}-of-00003.parquet")))
    for i in range(t.num_rows):
        l = str(t["final_label"][i].as_py())
        if l not in ("correct", "in_correct"): continue
        p = f"{D}/r{n}_{i}"; open(p, "wb").write(t["audio"][i].as_py()["bytes"]); J.append({"name": f"retasy{n}_{i}", "u": p, "aya": t["Aya"][i].as_py(), "lab": l, "top": 1})
for i, l in enumerate(get(H + "sobolev210/quran-recitation-errors/resolve/main/metadata.jsonl").decode().splitlines()):
    r = json.loads(l)
    if r["riwayah"] != "Hafs" or not str(r["ayah"]).isdigit(): continue
    p = f"{D}/s{i}"; open(p, "wb").write(get(H + "sobolev210/quran-recitation-errors/resolve/main/" + urllib.request.quote(r["file_name"]))); J.append({"name": f"sob_{i}", "u": p, "s": int(r["surah"]), "a": int(r["ayah"]), "lab": {"by": r["reviewer_id"], "text": r["text"], "errors": {k: v for k, v in (r.get("errors") or {}).items() if v}}, "top": 1})
json.dump(J, open(OUT, "w"), ensure_ascii=False); print(len(J), "recitations")
