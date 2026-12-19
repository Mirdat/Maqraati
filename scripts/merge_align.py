"""Merge word alignments (data/yasser_saudi_w/<s>.json) into data/yasser_saudi.json
(new ayah cuts) and write data/align_report.md for checking."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qtext

MAIN = os.path.join(qtext.ROOT, "data/yasser_saudi.json")
WD = os.path.join(qtext.ROOT, "data/yasser_saudi_w")
main = json.load(open(MAIN))
rows, weak = [], []
for f in sorted(glob.glob(f"{WD}/*.json"), key=lambda p: int(re.findall(r"(\d+)\.json$", p)[0])):
    s = int(re.findall(r"(\d+)\.json$", f)[0]); d = json.load(open(f))
    n = len(qtext.Q["t"][s - 1])
    assert len(d["segs"]) == n and len(d["w"]) == n, f"surah {s}: wrong ayah count"
    for a in range(n):
        assert len(d["w"][a]) == len(qtext.words(s, a + 1)), f"{s}:{a+1} word count"
        st = [x for x in d["w"][a] if x is not None]
        assert st == sorted(st), f"{s}:{a+1} word times not in order"
    e = main.setdefault(str(s), {"u": d["u"]})
    e["segs"] = d["segs"]; e["w"] = d["w"]          # w: one start per mushaf word glyph (null = ۞/۩)
    if d.get("e"): e["e"] = d["e"]                    # e: {ayah: [[time, glyph], ...]} where words repeat
    else: e.pop("e", None)
    e.pop("score", None)
    conf = d["conf"]
    rows.append(f"| {s} | {qtext.Q['s'][s-1][0]} | {d['dur']/60:.1f} | {'yes' if d['b'] else 'no'} | "
                f"{sum(conf)/len(conf):.2f} | {min(conf):.2f} ({conf.index(min(conf))+1}) |")
    chk = d.get("chk") or [0] * n
    for a, c in enumerate(conf):
        if c < -1.2 or chk[a] > .25: weak.append((c, s, a + 1, chk[a]))
json.dump(main, open(MAIN, "w"), separators=(",", ":"))
weak.sort()
rep = ["# Yasser Ad-Dosari (Saudi Center) — word alignment report", "",
       "conf = average log-probability of the aligned letters (closer to 0 = the model heard the text clearly).", "",
       "| Surah | Name | Min | Basmala | Conf avg | Lowest ayah |", "|---|---|---|---|---|---|"] + rows + \
      ["", f"## Ayahs to listen to first ({len(weak)}: conf below -1.2 or re-check moved a word > 0.25 s)", ""] + \
      [f"- {s}:{a} conf {c:.2f}, re-check moved words by {m:.2f}s" for c, s, a, m in weak[:300]]
open(os.path.join(qtext.ROOT, "data/align_report.md"), "w").write("\n".join(rep) + "\n")
print(f"merged {len(rows)} surahs, {len(weak)} weak ayahs")
