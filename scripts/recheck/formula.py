"""the closing formula (sadaqa llaahu l-ʿaziim) inside a piece"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import glob,re
for p in sorted(glob.glob("/tmp/rl/new_*.json")):
    r=os.path.basename(p)[4:-5]; N=json.load(open(p)); D=data(r); F=files(D); out={}
    for k,(u,d,ay) in enumerate(F):
        f=f"/tmp/rl/lab2/{r}/{k}.npz"
        if not os.path.exists(f): continue
        z=np.load(f)
        for n in "ab":
            t=z[n+"t"]*.02; c=[(float(x),V[int(q)]) for x,q in zip(t,z[n+"k"]) if RED[q]]; s="".join(x[1] for x in c)
            for m in re.finditer("(صدق|دق|صد|ق)[ٱ]?لل?ه?[ٱ]?ل?ع[ظذزض]",s):
                a,b=c[m.start()][0],c[m.end()-1][0]
                if b-a>7: continue
                w=[(s_,a_) for s_,a_ in ay if N[str(s_)]["segs"][a_-1] and N[str(s_)]["segs"][a_-1][0]<b and N[str(s_)]["segs"][a_-1][1]>a+.3]
                if w: 
                    g=N[str(w[0][0])]["segs"][w[0][1]-1]; out.setdefault((w[0],round(a)),(w[0],round(a,1),round(b,1),g,m.group(0),"last word",N[str(w[0][0])]["w"][w[0][1]-1][-1]))
    L=[v for v in out.values() if v[0] not in ((69,33),)]
    if L: print(r,len(L),*L[:14],sep="\n    ")
