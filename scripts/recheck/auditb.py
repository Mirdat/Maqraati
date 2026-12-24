"""auditb.py rec...: borders that lie in the voice although it was much quieter a little before (after the last letter of the ayah before): the beginning of the ayah would then be cut off"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
MIN=float(os.environ.get("MIN",".1")); D_=float(os.environ.get("DEP","8"))
def scan(rec):
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        e=None
        for s,a in ay:
            E=N[str(s)]
            if a==1 or E.get("fs"): continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]
            if not g or not w or not pv or not E["w"][a-2]: continue
            if any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if e is None: z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(5)/5,"same"); rt=np.sort(np.concatenate([z["at"],z["bt"]]))*.02
            i0=int(g[0]*50); lw=E["w"][a-2][-1]; q0=max(int((lw+.25)*50),i0-90)
            if i0-q0<6: continue
            hi=np.percentile(e[max(0,i0-200):i0+250],80); s0=e[i0:i0+4].mean(); v=e[q0:i0]; j=int(np.argmin(v)); mn=v[j]
            if hi-s0>.45*min(ty,30) or s0-mn<D_: continue
            th=mn+.4*(s0-mn); q=j
            while q<len(v)-1 and v[q+1]<th: q+=1
            back=(len(v)-1-q)*.02
            if back<MIN: continue
            H=[]
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; H.append("".join(V[x] for x in c[(t>=(q0+q)*.02)&(t<g[0]+.25)]))
            out.append((round(back,2),s,a,g[0],round((q0+q)*.02,2),int(hi-s0),int(hi-mn),H,"".join(V[c] for c in letters((s,a,0))[:4]) if letters((s,a,0)) else ""))
    return ty,out
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,o=scan(rec); o.sort(key=lambda x:-x[0]); print(rec,"typ",ty,len(o)); 
        for x in o[:int(os.environ.get("TOP","8"))]: print("    ",*x)
