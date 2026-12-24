"""patch.py rec s,s,s: cuts only these surahs again and puts them into new_<rec>.json"""
import sys;sys.path.insert(0,"/tmp/rl")
import make, json
rec=sys.argv[1]; only=[int(x) for x in sys.argv[2].split(",")]; D,N,I=make.make(rec,only); P=f"/tmp/rl/new_{rec}.json"; O=json.load(open(P)); touched={q[0] for k in I["HH"] for q in I["F"][k][2]}
for s in only:
    if s in touched: O[str(s)]=N[str(s)]
json.dump(O,open(P,"w"),ensure_ascii=False,separators=(",",":")); print(rec,"patched",[s for s in only if s in touched],dict(I["stat"]))
