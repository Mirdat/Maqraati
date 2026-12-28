"""data/themes.json: which ayahs belong to one subject, for the bands on the page (التفصيل الموضوعي).
  python3 scripts/themes.py <topics.json> <unwan.json>
b: the division printed in «التفسير الموضوعي للحافظ المتقن» (Dar Ghar Hira, Damascus), from github.com/meibassam/Quran-Data-JSON: the places and the kind of each
   subject only; its wording is shown live from that library. s[surah-1] = [[from, to, kind, 1 when it stands inside a larger one], ...], in the order of that file.
u: «العنوان لموضوعات القرآن» by Ahmad Mahmoud Shams, after the thesis of Dr. Muna As-Suwailimi, from github.com/ashamsITQAN/unwan (the app looks there for newer
   versions, which its licence asks for): s[surah-1] = [[from, to, title, 1 when the title is only proposed], ...]. Its machine-made splits of long subjects are left out."""
import json, os, sys
KIND = {"آيات الله في الكون": ("آيات الله في الكون والأنفس والآفاق", "Allah's signs in creation"), "دلائل قدرة الله": ("دلائل قدرة الله وعلمه وصفاته", "Allah's power, knowledge and attributes"), "نعم الله": ("نعم الله على عباده", "Allah's favours"), "سنة الله": ("سنة الله في العباد", "Allah's way with His servants"), "عرض الحقائق": ("الحقائق الإيمانية والاعتقادية", "Truths of faith"),
        "الجنة": ("الجنة وأوصافها", "Paradise"), "المؤمنين": ("المؤمنون وصفاتهم وثوابهم", "The believers"), "الجهاد": ("الجهاد وثواب المجاهدين", "Striving in Allah's cause"), "جهنم": ("جهنم وأوصافها", "Hellfire"), "الكافرين": ("الكافرون والمنافقون وعقابهم", "Disbelievers and hypocrites"), "صفات الإنسان": ("صفات الإنسان", "The nature of man"),
        "الحساب": ("الحساب والقيامة والموت", "Death, resurrection and reckoning"), "ردّ مزاعم": ("ردّ مزاعم المشركين", "Answer to the polytheists"), "أوصاف النبي": ("أوصاف النبي ﷺ ومهماته", "The Prophet ﷺ"), "غزوات": ("غزوات النبي ﷺ", "The Prophet's battles ﷺ"), "قصص الأنبياء": ("قصص الأنبياء", "Stories of the prophets"),
        "أحوال الأمم": ("أحوال الأمم السابقة", "Earlier nations"), "آيات الأحكام": ("آيات الأحكام", "Rulings"), "القرآن الكريم": ("القرآن الكريم ومكانته", "The Quran"), "تحدي": ("تحدي القرآن أن يؤتى بمثله", "The challenge of the Quran"), "ضرب الأمثال": ("ضرب الأمثال", "Parables")}
KEYS = list(KIND)
def kind(c): r = [i for i, k in enumerate(KEYS) if c.startswith(k)]; assert len(r) == 1, c; return r[0]
def main(b, u):
    b, u = json.load(open(b, encoding="utf8")), json.load(open(u, encoding="utf8")); N = [s["ayah_count"] for s in b["surahs"]]; B = []
    for s in b["surahs"]:
        L = [[t["from"], t["to"], kind(t["category"])] + ([1] if t.get("parent_range") else []) for t in s["topics"]]; B.append(L)
        assert {a for t in L for a in range(t[0], t[1] + 1)} == set(range(1, s["ayah_count"] + 1)), s["number"]
    U = [[] for _ in N]
    for t in u["topics"]: assert 1 <= t["from"] <= t["to"] <= N[t["surah"] - 1]; U[t["surah"] - 1].append([t["from"], t["to"], t["title"]] + ([1] if t["status"] != "original" else []))
    for L in U: L.sort(); assert all(x[1] < y[0] for x, y in zip(L, L[1:]))
    json.dump({"b": {"k": [KIND[k] for k in KEYS], "s": B}, "u": {"v": u["version"], "s": U}}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/themes.json"), "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(sum(map(len, B)), sum(map(len, U)))
if __name__ == "__main__": main(*sys.argv[1:3])
