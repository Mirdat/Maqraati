import sys; sys.path.insert(0,"/tmp/rl")
from make import *
for q in sys.argv[1:]:
    rec,s=q.split("/"); s=int(s); D=data(rec); F=files(D); k=next(i for i,(u,d,ay) in enumerate(F) if (s,1) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)); e=json.load(open(f"/tmp/rl/new_{rec}.json"))[str(s)]
    g=e["segs"][0]; print("==",q,g,e["w"][0][:5],(e.get("r") or [None])[0] or "", " ".join(w for w in QPC[s-1][0][:4]))
    t0=max(0,g[0]-9); t1=g[0]+4
    for n in "ab":
        t,c=z[n+"t"]*.02,z[n+"k"];m=(t<t1)&(t>=t0);print("  ",n," ".join(f"{V[q]}{v:.1f}" for v,q in zip(t[m],c[m]))[:620])
    st=max(5,int((t1-t0)*50/110)); print("   from",round(t0,1),"every",st*.02," ".join(("[" if abs(j*.02-g[0])<st*.01 else "")+str(int(L[j:j+st].max())) for j in range(int(t0*50),int(t1*50),st)))
