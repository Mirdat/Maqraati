"""lead.py rec...: ayahs whose first word begins long after the piece begins: what is heard there, and how loud is it? FIX=1 lets the first word begin with the voice when nothing else is heard."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
FIX=os.environ.get("FIX"); LIM=float(os.environ.get("LIM",".62"))
for rec in sys.argv[1:]:
    P=f"/tmp/rl/new_{rec}.json"; N=json.load(open(P)); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"; z=None
        for s,a in ay:
            E=N[str(s)]
            if a==1 or E.get("fs"): continue
            g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            J=next((j for j in E.get("jn",[]) if j[0]==a),None); R=(J[2] if J and len(J)>2 else None) or ((E.get("r") or [[]]*400)[a-1] if not J else None)
            f=min(t for t,q in R if q>=0) if R else w[0]
            if f-g[0]<=LIM or R and any(q==-1 and t<f for t,q in R): continue
            if z is None: z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
            i0,i1=int(g[0]*50),int(f*50); hi=np.percentile(e[max(0,i0-100):i1+300],80); lo=hi-.5*min(ty,30); on=next((i for i in range(i0,i1) if e[i]>=lo and (e[i:i+8]>=lo).mean()>.8),i1)*.02
            H=[]
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; H.append("".join(V[q] for q in c[(t>=g[0]-.05)&(t<f+.25)]))
            nx=w[1] if len(w)>1 else g[1]
            out.append((round(f-on,2),s,a,g[0],round(on,2),f,nx,H,WORDS[s-1][a-1][0]))
            if FIX and f-on>.25: pass
    out.sort(key=lambda x:-x[0]); print(rec,len(out))
    for x in out[:int(os.environ.get("TOP","12"))]: print("   ",*x)
