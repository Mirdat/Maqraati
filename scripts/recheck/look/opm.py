import sys; sys.path.insert(0,"/tmp/rl")
from make import *
for q in sys.argv[1:]:
    rec,s=q.split("/"); s=int(s); D=data(rec); F=files(D); k=next(i for i,(u,d,ay) in enumerate(F) if (s,1) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)); e=json.load(open(f"/tmp/rl/new_{rec}.json"))[str(s)]
    g=e["segs"][0]; w=e["w"][0]; nx=w[1] if len(w)>1 else e["w"][1][0]; print("==",q,"piece",g,"w0",w[0],"next",nx,(e.get("r") or [None])[0] or "", QPC[s-1][0][0],"jn",[j[:2] for j in e.get("jn",[])][:2])
    t0=max(0,g[0]-10); t1=nx+1.5
    for n in "b":
        t,c=z[n+"t"]*.02,z[n+"k"];m=(t<t1)&(t>=t0);print("  ",n," ".join(f"{V[q]}{v:.1f}" for v,q in zip(t[m],c[m]))[:560])
    st=max(5,int((t1-t0)*50/100)); print("   from",round(t0,1),"every",st*.02," ".join(("[" if abs(j*.02-g[0])<=st*.01 else "")+str(int(L[j:j+st].mean())) for j in range(int(t0*50),int(t1*50),st)))
