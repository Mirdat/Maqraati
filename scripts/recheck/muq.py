import json,sys;sys.path.insert(0,"/tmp/rl")
from rl import MUQ
for rec in sys.argv[1:]:
    D=json.load(open(f"/home/claude/maqraati/data/{rec}.json")); N=json.load(open(f"/tmp/rl/new_{rec}.json"))
    for s,a in sorted(MUQ):
        o,n=D[str(s)]["segs"][a-1],N[str(s)]["segs"][a-1]
        if o!=n and not(abs(o[0]-n[0])<.6 and abs(o[1]-n[1])<.6): print("  letters",rec,s,a,o,n,[g[:2] for g in N[str(s)].get("jn",[]) if g[0]<=a<=g[1]])
