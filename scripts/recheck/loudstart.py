"""loudstart.py rec...: beginnings in the voice though a stop follows before the first word"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    D=data(rec);F=files(D);N=json.load(open(os.environ.get("PAT","/tmp/rl/new_%s.json")%rec)); R=[]; ty=json.load(open(RF)).get(rec,{}).get("typ",16.0)
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            i=int(g[0]*50); j=int(min(w[0],g[0]+4)*50); hi=np.percentile(e[max(0,i-300):i+300],80)
            if j-i<6: continue
            q=e[i:j+1].min(); 
            if e[max(0,i-2):i+3].mean()>=hi-.45*min(ty,30) and q<hi-.7*min(ty,30) : R.append((round(w[0]-g[0],2),s,a,int(e[i]),int(q),int(hi)))
    R.sort(reverse=True); print(rec,"typ",ty,"loud beginnings with a stop after them:",len(R),R[:12],flush=True)
