"""hear.py for the English Mukhtasar: mkh_hear.py <surah>:<t0>-<t1> ...   (Arabic letters heard second by second; English comes out as nonsense letters)"""
import json, os, subprocess, sys
D = json.load(open("data/mukhtasar_en.json")); by = {}
for a in sys.argv[1:]: s, r = a.split(":"); by.setdefault(s, []).append(r)
for s, rs in by.items(): subprocess.run([sys.executable, "scripts/hear.py", D[s]["u"], s, *rs], check=False)
