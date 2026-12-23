"""Length of the mp3quran files of Al-Ma'sarawi against archive.org's, which are labelled "Hafs, qasr al-munfasil"."""
import json, subprocess, urllib.request
def dur(u): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", u], capture_output=True, text=True).stdout or 0)
for it, s in (("045_20210429_202104", 45), ("046_20210429_202104", 46), ("025_20210429_202104", 25)):
    j = json.load(urllib.request.urlopen(f"https://archive.org/metadata/{it}", timeout=60)); F = [f for f in j["files"] if f["name"].lower().endswith(".mp3")]
    print("LEN", s, "mp3quran", dur(f"https://cdn.mp3quran.net/audio/ahmad-masarawi/r1/{s:03d}.mp3"), "archive", [(f["name"][:40], f.get("length"), f.get("size")) for f in F], j["metadata"].get("title"), "|", str(j["metadata"].get("description"))[:300])
