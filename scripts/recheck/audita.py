"""audita.py rec...: borders that lie in the voice although it falls much deeper a little later, before the first word (the end of the ayah before is then cut off and heard at the beginning of the next)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
MIN=float(os.environ.get("MIN",".14")); D_=float(os.environ.get("DEP","8"))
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
            if not g or not w or not pv or not -.05<g[0]-pv[1]<.25: continue
            if any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            J=next((j for j in E.get("jn",[]) if j[0]==a),None); R=(J[2] if J and len(J)>2 else None) or ((E.get("r") or [[]]*400)[a-1] if not J else None)
            f=min(t for t,q in R if q>=0) if R else w[0]; nx=w[1] if len(w)>1 else g[1]
            if e is None: z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(5)/5,"same")
            i0=int(g[0]*50); i1=int(min(f+.12,nx-.05)*50)
            if i1-i0<8: continue
            hi=np.percentile(e[max(0,i0-200):i1+200],80); s0=e[i0:i0+4].mean(); v=e[i0:i1]; j=int(np.argmin(v)); mn=v[j]
            if hi-s0>.6*min(ty,30) or s0-mn<D_: continue
            th=mn+.4*(s0-mn); o=j
            while o>0 and v[o-1]<th: o-=1
            q=j
            while q<len(v)-1 and v[q+1]<th: q+=1
            if o*.02<MIN: continue
            out.append((round(o*.02,2),s,a,g[0],round((i0+o)*.02,2),round((i0+q)*.02,2),f,int(hi-s0),int(hi-mn)))
    return ty,out
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,o=scan(rec); o.sort(reverse=True); print(rec,"typ",ty,len(o),"|",*[f"{x[1]}:{x[2]}({x[0]}s {x[7]}->{x[8]}dB)" for x in o[:int(os.environ.get("TOP","18"))]])
