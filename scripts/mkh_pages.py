"""How the publisher's own video pages give the time of each verse (to compare our cuts with)."""
import re, urllib.request
for s in (112, 67, 36):
    t = urllib.request.urlopen(urllib.request.Request(f"https://mokhtasrmedia.com/english/{s:03d}/", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    print("==", s, len(t)); i = 0
    for m in list(re.finditer(r"(?i)chapter|data-t|data-start|\d+:\d\d", t))[:12]: print("   ", re.sub(r"\s+", " ", t[max(0, m.start() - 120):m.end() + 160]))
    print("   durations", re.findall(r'"duration"\s*:\s*"?([^",}]+)', t)[:4], re.findall(r"PT[0-9HMS]+", t)[:4]); print("   scripts", re.findall(r'<script[^>]*>(.{0,400})', t, re.S)[:4]); print("   media", re.findall(r'[^"\s]+\.(?:mp4|mp3|vtt|json)[^"\s]*', t)[:8])
