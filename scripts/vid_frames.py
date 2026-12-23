"""Frames of the publisher's English video of a surah, put on a branch of their own to look at.  vid_frames.py <branch> <surah>:<t,t,...> ..."""
import os, re, subprocess, sys, urllib.request
H = {"User-Agent": "Mozilla/5.0"}; br = sys.argv[1]; os.makedirs("/tmp/f", exist_ok=True)
for a in sys.argv[2:]:
    s, ts = a.split(":"); s = int(s); t = urllib.request.urlopen(urllib.request.Request(f"https://mokhtasrmedia.com/english/{s:03d}/", headers=H), timeout=60).read().decode()
    u = "https://mokhtasrmedia.com" + re.search(r'/media/v720/english/[^"\']+?\.(?:mp4|m4v)[^"\']*', t)[0]; r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=300); open("/tmp/v.mp4", "wb").write(r.read())
    print(s, u, os.path.getsize("/tmp/v.mp4") // 1000000, "MB", subprocess.run("ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of csv=p=0 /tmp/v.mp4", shell=True, capture_output=True, text=True).stdout.split())
    print("  subtitles?", subprocess.run("ffprobe -v error -select_streams s -show_entries stream=index,codec_name -of csv=p=0 /tmp/v.mp4", shell=True, capture_output=True, text=True).stdout.split())
    for x in ts.split(","): subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", x, "-i", "/tmp/v.mp4", "-frames:v", "1", "-q:v", "4", f"/tmp/f/{s}_{float(x):07.1f}.jpg"])
print(sorted(os.listdir("/tmp/f")))
subprocess.run(f"cd /tmp/f && git init -q . && git config user.name Claude && git config user.email noreply@anthropic.com && git add . && git commit -qm frames && git push -q https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY HEAD:refs/heads/{br}", shell=True, check=True)
