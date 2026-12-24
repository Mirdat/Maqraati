"""what is heard before the first ayah of a surah, when it is not the basmala (nor the seeking of refuge)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def lcs(a,b):
    P=[0]*(len(b)+1)
    for c in a:
        R=[0]
        for i,d in enumerate(b): R.append(max(P[i+1],R[-1],P[i]+(c==d)))
        P=R
    return P[-1]
B=[c for w in BAS for c in reduce_word(w)]
for rec in sys.argv[1:]:
    D=data(rec);F=files(D);N=json.load(open(f"/tmp/rl/new_{rec}.json"));R=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p)
        for s,a in ay:
            if a!=1 or s in (1,9): continue
            g=N[str(s)]["segs"][0]
            if not g: continue
            lo=max([N[str(s2)]["segs"][a2-1][1] for s2,a2 in ay if N[str(s2)]["segs"][a2-1] and N[str(s2)]["segs"][a2-1][1]<=g[0]+.01 and (s2,a2)!=(s,1)] or [0.0]); best=0; H=""
            if (N[str(s)].get("r") or [None])[0]: continue
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; m=(t>=lo)&(t<g[0]+.35); L=[int(RED[q]) for q in c[m] if RED[q]]; v=lcs(L,B)/len(B)
                if v>=best: best=v; H="".join(V[q] for q in c[m])
            if best<.6 and g[0]-lo>1.2 and len(H)>5: R.append((s,round(best,2),round(lo,1),g[0],H[:60]))
            elif g[0]-lo<=1.2: 
                # nothing before it: is the first word whole?
                w=[c for c in reduce_word(WORDS[s-1][0][0])]; 
    print(rec,len(R),*R[:12],sep="\n    " if R else " ",flush=True)
