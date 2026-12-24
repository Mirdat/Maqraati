"""lv.py rec/s:a [from to]: loudness every .1 s and the letters of both listeners there"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for q in sys.argv[1:]:
    rec,x=q.split("/"); x=x.split("@"); s,a=map(int,x[0].split(":")); N=json.load(open(f"/tmp/rl/new_{rec}.json"))[str(s)]; g=N["segs"][a-1]; w=N["w"][a-1]
    F=files(data(rec)); k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
    t0,t1=(float(x[1].split("-")[0]),float(x[1].split("-")[1])) if len(x)>1 else (g[0]-float(os.environ.get("BEF","1")),w[min(1,len(w)-1)]+.3)
    print("==",q,"piece",g,"w",w[:4],"ev",((N.get("r") or [[]]*400)[a-1])[:6]); 
    for n in "ab":
        t=z[n+"t"]*.02; m=(t>=t0)&(t<t1); print("  ",n," ".join(f"{V[v]}{y:.1f}" for y,v in zip(t[m],z[n+"k"][m])))
    print("  "," ".join((f"[{j*.02:.1f}] " if (j-int(t0*50))%50==0 else "")+str(int(L[j:j+5].mean())) for j in range(int(t0*50),int(t1*50),5)))
