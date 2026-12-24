import sys;sys.path.insert(0,"/tmp/rl")
from make import *
rec=sys.argv[1]; N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); url={u:k for k,(u,d,ay) in enumerate(F)}; Z={}
for s in range(1,115):
    E=N[str(s)]; a=NAY[s-1]; g=E["segs"][a-1]; w=E["w"][a-1]; f=E["fs"][E["f"][a-1]] if "fs" in E else E; k=url[f["u"]]; z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4); D=len(L)*.02
    ev=[(int(p),V[v],n) for n in "ab" for p,v in zip(z[n+"t"],z[n+"k"]) if RED[v]]; out=[]; t0=g[1]-1.3; t1=min(D,g[1]+1.2)
    for j in range(int(t0*50),int(t1*50),2):
        if j<=round(g[1]*50)<j+2: out.append("‖")
        for p,c,n in ev:
            if j<=p<j+2: out.append(c+("ᵇ" if n=="b" else ""))
        if j<len(L): out.append(str(int(L[j:j+2].mean())))
    print(s,"end",g[1],"file ends",round(D,2),"(%.1f left)"%(D-g[1]),QPC[s-1][a-1][-1],"|"," ".join(out))
