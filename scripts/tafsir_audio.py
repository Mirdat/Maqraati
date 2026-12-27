"""Tafsirs that are read aloud from a book whose text is known: where every word of the text is in the sound.
  tafsir_audio.py plan <jobs> [ids]     the files of scripts/ta_src.json shared out over so many jobs, as JSON
  tafsir_audio.py hear <id:key,...>     letter probabilities and loudness of the files -> em/<id>_<key>.npz
  tafsir_audio.py dump <id:key,...>     the letters heard with their frames, and the pauses, small enough to take home -> hyp/<id>_<key>.json"""
import glob, json, os, sys, time
mode, args, sys.argv = sys.argv[1], sys.argv[2:], ["tafsir_audio", "-"]
import numpy as np
SRC = json.load(open("scripts/ta_src.json")); SR, FPS = 16000, 50.0

if mode == "plan":
    n = int(args[0]); ids = args[1].split(",") if len(args) > 1 and args[1] else list(SRC); B = [[0, []] for _ in range(n)]
    def files(q): i, _, k = q.partition(":"); return [(i, x) for x in SRC[i] if not k or (x[0] != k[1:] if k[0] == "!" else x[0] == k)]      # a book, one of its files (saadi:002), or all but one (saadi:!002)
    for d, k in sorted(((x[2] + 60, f"{i}:{x[0]}") for q in ids for i, x in files(q)), reverse=True): b = min(B, key=lambda b: b[0]); b[0] += d; b[1].append(k)
    B = [b for b in B if b[1]]; print(json.dumps([",".join(b[1]) for b in B])); print([round(b[0] / 3600, 1) for b in B], file=sys.stderr)

if mode == "hear":
    sys.path.insert(0, "scripts"); from align2 import get, decode, emissions, rms_frames, mp3_index
    os.makedirs("em", exist_ok=True); bad = []
    for q in args[0].split(","):
        i, key = q.split(":"); url = next(x[1] for x in SRC[i] if x[0] == key)
        try:
            t0 = time.time(); b = get(url); x = decode(b); offs, sr = mp3_index(b); sizes = np.diff(offs); n = len(offs); t1 = time.time()
            hdr = int.from_bytes(b[offs[0]:offs[0] + 4], "big"); v1 = hdr >> 19 & 3 == 3; spf = 1152; dur = n * spf / sr      # mp3_index doubles the rate of an MPEG-2 file
            kbps = ([0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320] if v1 else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160])[hdr >> 12 & 15]
            tag = [t.decode() for t in (b"Xing", b"Info", b"VBRI", b"LAME") if t in b[max(0, offs[0] - 1500):offs[0] + 400]]
            k = kbps * 125 / ((offs[-1] - offs[0]) / ((n - 1) * spf / sr))            # Chrome counts bytes at the rate named in the first frame
            u, c = np.unique(sizes, return_counts=True); info = {"u": url, "sz": len(b), "frames": n, "sr": sr, "dur": round(dur, 2), "first": int(offs[0]), "sizes": [[int(p), int(r)] for p, r in sorted(zip(u, c), key=lambda v: -v[1])[:4]], "kinds": len(u), "kbps": kbps, "k": round(k, 6), "tag": tag}
            true = np.arange(n) * spf / sr; there = (np.array(offs) - offs[0]) / (kbps * 125); info["off"] = [round(float((there - true)[int(r * (n - 1))]), 2) for r in (.1, .25, .5, .75, 1)]
            em = emissions(x); np.savez(f"em/{i}_{key}.npz", em=np.maximum(em.numpy(), -30).round(2).astype(np.float16), rms=rms_frames(x).astype(np.float32), info=json.dumps(info))
            print(q, info, "decoded", round(len(x) / SR, 2), f"{t1 - t0:.0f}s + {time.time() - t1:.0f}s", flush=True); del b, x, em
        except Exception as ex: bad.append(q); print(q, "FAILED", repr(ex)[:300], flush=True)
    if bad: raise SystemExit(f"failed: {bad}")

if mode == "dump":
    sys.path.insert(0, "scripts"); import torch
    from align2 import greedy
    os.makedirs("hyp", exist_ok=True)
    for f in sorted(glob.glob("em/*.npz")):
        z = np.load(f); em = torch.from_numpy(z["em"].astype(np.float32)); rms = z["rms"]; T = em.shape[0]; rms = np.pad(rms, (0, max(0, T - len(rms))))[:T]; hyp, hf = greedy(em); hf = np.array(hf)
        thr = max(np.percentile(rms, 75) * .06, np.percentile(rms, 8) * 2.0); q = np.concatenate([[False], rms < thr, [False]]); d = np.diff(q.astype(np.int8)); a, b = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]; k = b - a >= 6
        name = os.path.basename(f)[:-4]
        json.dump({"hyp": hyp, "hf": np.diff(np.concatenate([[0], hf])).tolist(), "qa": np.diff(np.concatenate([[0], a[k]])).tolist(), "qn": (b - a)[k].tolist(), "T": T, "info": json.loads(str(z["info"]))}, open(f"hyp/{name}.json", "w"), ensure_ascii=False, separators=(",", ":")); print(name, T, len(hyp), flush=True)
