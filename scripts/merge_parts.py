import json, glob
base = json.load(open("data/yasser_saudi.json"))
n = 0
for f in glob.glob("parts/**/*.json", recursive=True):
    for s, v in json.load(open(f)).items():
        base[s] = v; n += 1
json.dump(base, open("data/yasser_saudi.json", "w"), separators=(",", ":"))
print("merged", n, "surahs")
