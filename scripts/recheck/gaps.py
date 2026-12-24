"""gaps.py rec...: is something as loud as the voice left out between two pieces that follow each other?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    D=data(rec);F=files(D);N=json.load(open(os.environ.get("NEW",f"/tmp/rl/new_{rec}.json"))); R=[]; ng=0
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)); G=sorted((N[str(s)]["segs"][a-1],s,a) for s,a in ay if N[str(s)]["segs"][a-1])
        for (g,s,a),(h,s2,a2) in zip(G,G[1:]):
            if h[0]-g[1]<.2: continue
            ng+=1; i,j=int(g[1]*50),int(h[0]*50); w=e[max(0,i-300):j+300]; hi=np.percentile(w,85); v=e[i:j]; m=v>=hi-7; r=b=0
            for x in m:
                r=r+1 if x else 0; b=max(b,r)
            if b>=9: R.append((round(b*.02,2),s,a,round(h[0]-g[1],2)))
    R.sort(reverse=True); print(rec,"gaps",ng,"with a loud sound > .18 s:",len(R),R[:16],flush=True)
