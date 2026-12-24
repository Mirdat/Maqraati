"""cutlook.py rec s:a ... : known times (shifted) beside the new ones, the cut, the levels"""
import sys,json,os;sys.path.insert(0,"/tmp/rl")
from make import *
R0="/home/claude/maqraati/"
rec=sys.argv[1]; load_rule(rec); D=data(rec); F=files(D); EA=json.load(open(R0+f"data/w/ea_{EA_ID[rec]}.json")); N=json.load(open(os.environ.get("PAT","/tmp/rl/new_%s.json")%rec))
for z_ in sys.argv[2:]:
    s,a=map(int,z_.split(":")); e=N[str(s)]; g=e["segs"][a-1]; w=e["w"][a-1]; r=(e.get("r") or [None]*400)[a-1]; o=EA[str(s)][a-1]
    old=[(t,i) for t,i in o] if isinstance(o[0],list) else [(t,i) for i,t in enumerate(o)]; new=[(t,i) for t,i in r] if r else [(t,i) for i,t in enumerate(w)]
    fo={}; fn={}
    for t,i in old: fo.setdefault(i,t)
    for t,i in new: fn.setdefault(i,t)
    b=float(np.median([fn[i]-fo[i] for i in fo if i in fn]))
    print(rec,z_,"cut",g,"before",e["segs"][a-2] if a>1 else None,"next",e["segs"][a] if a<len(e["segs"]) else None,"jn",[q[:2] for q in e.get("jn",[]) if q[0]<=a<=q[1]])
    print("   known"," ".join(f"{i}@{t+b:.1f}" for t,i in old)[:420]); print("   new  "," ".join(f"{i}@{t:.1f}" for t,i in new)[:420])
    k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)); t0=min(t+b for t,i in old)
    lo,hi=max(0,min(t0,g[0])-1.2),max(t0,g[0])+.6; st=max(5,int((hi-lo)*50/80))
    print("   levels",round(lo,1),"every",round(st*.02,2)," ".join(("[" if abs(j*.02-g[0])<st*.01 else "")+("^" if abs(j*.02-t0)<st*.01 else "")+str(int(L[j])) for j in range(int(lo*50),min(len(L),int(hi*50)),st)))
    for n in "ab":
        t,c=z[n+"t"]*.02,z[n+"k"];m=(t>=lo)&(t<hi);print("   ",n," ".join(f"{V[q]}{v:.1f}" for v,q in zip(t[m],c[m]))[:420])
