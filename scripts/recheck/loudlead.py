"""loudlead.py rec...: pieces that are loud from their first moment on and whose first word comes later: is it the end of the ayah before?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
LIM=float(os.environ.get("LIM",".5"))
for rec in sys.argv[1:]:
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"; z=None
        for s,a in ay:
            E=N[str(s)]
            if a==1 or E.get("fs"): continue
            g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            J=next((j for j in E.get("jn",[]) if j[0]==a),None); R=(J[2] if J and len(J)>2 else None) or ((E.get("r") or [[]]*400)[a-1] if not J else None)
            f=min(t for t,q in R if q>=0) if R else w[0]
            if f-g[0]<=LIM: continue
            if z is None: z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
            i0,i1=int(g[0]*50),int(f*50); hi=np.percentile(e[max(0,i0-100):i1+300],80); st=e[i0:i0+8].mean()
            if hi-st>.55*min(ty,30): continue
            H=[]
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; H.append("".join(V[q] for q in c[(t>=g[0]-.6)&(t<g[0]+.1)])+"|"+"".join(V[q] for q in c[(t>=g[0]+.1)&(t<f+.15)]))
            pv=E["segs"][a-2]; out.append((round(f-g[0],2),f"{s}:{a}",g[0],f,"start dB under",int(hi-st),"least",int(hi-e[i0:i1+5].min()),"prev end",pv[1] if pv else None,H))
    out.sort(key=lambda x:-x[0]); print(rec,len(out))
    for x in out[:int(os.environ.get("TOP","40"))]: print("   ",*x)
