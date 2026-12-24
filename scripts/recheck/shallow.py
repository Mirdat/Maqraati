"""shallow.py rec...: stops of a dry recording in which it hardly gets quiet: (depth in dB, how long the level stays under voice-12 dB between the last letter and the first)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]; n=0
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        e=None
        for s,a in ay:
            E=N[str(s)]
            if a==1 or E.get("fs"): continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]
            if not g or not w or not pv or not -.05<g[0]-pv[1]<.6: continue
            if any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if e is None: z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same")
            n+=1; nx=w[1] if len(w)>1 else g[1]; i0=int((g[0]-1.2)*50); i1=int(min(g[0]+1.0,nx-.05)*50); i0=max(i0,int((E["w"][a-2][-1]+.15)*50)); 
            if i1-i0<5: continue
            hi=np.percentile(e[max(0,i0-200):i1+200],80); v=e[i0:i1]; dep=hi-v.min(); lo=int((v<hi-.5*min(ty,40)).sum())*.02
            if dep<.62*min(ty,45): out.append((int(dep),round(lo,2),f"{s}:{a-1}"))
    out.sort(); print(rec,"typ",ty,"stops",n,"shallow",len(out),*[f"{x[2]}({x[0]},{x[1]})" for x in out[:int(os.environ.get("TOP","60"))]])
