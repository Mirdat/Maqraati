"""pieces that go on long after their last word (or whose first word comes long after the beginning)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); D=data(rec); F=files(D); T=[]; EV={}
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<=a<j[1] for j in E.get("jn",[])): continue
            i=len(w)-1
            while i>0 and not letters((s,a,i)): i-=1
            r=(E.get("r") or [None]*400)[a-1]; t=max([t_ for t_,i_ in r if i_==i]) if r and any(i_==i for _,i_ in r) else w[i]; J=next((j for j in E.get("jn",[]) if j[1]==a and len(j)>2),None)
            if J: t=max(t,max(x[0] for x in J[2] if x[1]>=0))
            i0,i1=int(t*50),int(g[1]*50); hi=np.percentile(e[max(0,i0-300):i1+50],80); v=e[i0:i1]>=hi-12; q=np.nonzero(np.convolve(v,np.ones(5),"valid")>=5)[0]; voice=(q[-1]+5)*.02 if len(q) else 0
            T.append((voice/(len(letters((s,a,i)))+2.5),voice,s,a,g,round(t,1)))
    T=np.array([(x[0],x[1]) for x in T]) if False else T; md=np.median([x[0] for x in T]); L=[(round(x[0]/md,1),round(x[1],1),x[2],x[3],x[4],x[5]) for x in T if x[0]>3.2*md and x[1]>3]; L.sort(reverse=True)
    if L: print(rec,"median",round(md,2),"long tails",len(L),*L[:10],sep="\n    ",flush=True)
