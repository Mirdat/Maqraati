"""the seeking of refuge, or a basmala, inside a piece where the text has none"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import glob,re
recs=sys.argv[1:] or [os.path.basename(p)[4:-5] for p in sorted(glob.glob("/tmp/rl/new_*.json"))]
for r in recs:
    N=json.load(open(f"/tmp/rl/new_{r}.json")); D=data(r); F=files(D); out={}
    for k,(u,d,ay) in enumerate(F):
        f=f"/tmp/rl/lab2/{r}/{k}.npz"
        if not os.path.exists(f): continue
        z=np.load(f)
        for n in "ab":
            t=z[n+"t"]*.02; c=[(float(x),V[int(q)]) for x,q in zip(t,z[n+"k"]) if RED[q]]; s="".join(x[1] for x in c)
            for name,pat in (("refuge","ع?و?ذ?ب?ٱ?لل?ه?من?ٱ?لشي?ط[ـٰ]*ن?"),("basmala","س?مٱ?لل?هٱ?لر?حم?[ـٰ]*ن?ٱ?لر?حيم")):
                for m in re.finditer(pat,s):
                    a,b=c[m.start()][0],c[m.end()-1][0]
                    if b-a>14 or m.end()-m.start()<9: continue
                    w=[(s_,a_) for s_,a_ in ay if N[str(s_)]["segs"][a_-1] and N[str(s_)]["segs"][a_-1][0]<b-.5 and N[str(s_)]["segs"][a_-1][1]>a+.8]
                    for q in w[:2]:
                        if q in ((27,30),(16,98),(3,36)) or name=="basmala" and q[1]==1: continue
                        out.setdefault((q,name,round(a/3)),(q,name,round(a,1),round(b,1),N[str(q[0])]["segs"][q[1]-1],m.group(0)[:30]))
    if out: print(r,len(out),*list(out.values())[:12],sep="\n    ",flush=True)
