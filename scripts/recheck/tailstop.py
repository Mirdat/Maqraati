"""pieces in whose end, after the last word, there is a stop and then a voice again (a takbir, aamiin, something said)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def find(rec,N):
    D=data(rec); F=files(D); R=[]; ty=json.load(open(RF)).get(rec,{}).get("typ",16.0)
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)); g_=np.diff(z["bt"]*.02); g_=g_[(g_>0)&(g_<1.2)]; pc=max(1.0,float(np.clip(g_.mean()/.095,.6,3))) if len(g_)>50 else 1.0
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or (s,a) in MUQ or any(j[0]<=a<j[1] for j in E.get("jn",[])): continue
            i=len(w)-1
            while i>0 and not letters((s,a,i)): i-=1
            r=(E.get("r") or [None]*400)[a-1]; t=max([t_ for t_,i_ in r if i_>=0]) if r else w[i]; J=next((j for j in E.get("jn",[]) if j[1]==a and len(j)>2),None)
            if J: t=max(x[0] for x in J[2] if x[1]>=0)
            i0,i1=int(t*50),min(len(e),int(g[1]*50)); 
            if i1-i0<75: continue
            hi=np.percentile(e[max(0,i0-300):i0+50],80); m=e[i0:i1]<hi-.6*min(ty,30); need=int((.4 if ty>=25 else .3)*pc*50); q=0; st=None
            for j,x in enumerate(m):
                q=q+1 if x else 0
                if q==need and j>25: st=j-need+1; break
            if st is None: continue
            v=e[i0+st:i1]>=hi-.4*min(ty,30); n=np.convolve(v,np.ones(5),"valid") if len(v)>=5 else np.zeros(1); h=int((n>=5).sum())
            if h>=int(.3*50): 
                o=st+int(np.nonzero(n>=5)[0][0]); R.append((s,a,g,round(t,1),round((i0+st)*.02,2),round((i0+o)*.02,2),round(h*.02,1)))
    return R
if __name__=="__main__":
    for rec in sys.argv[1:]:
        R=find(rec,json.load(open(f"/tmp/rl/new_{rec}.json"))); 
        if R: print(rec,len(R)," ".join(f"{s}:{a}[last {t} stop {x} voice {y}+{h} end {g[1]}]" for s,a,g,t,x,y,h in R[:16]),flush=True)
