import sys;sys.path.insert(0,"/tmp/rl")
from make import *
END=json.load(open("/tmp/wasl_end.json")); lo=float(sys.argv[1]); hi=float(sys.argv[2])
for rec in END:
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); url={u:k for k,(u,d,ay) in enumerate(F)}
    for key,(t,c,cur) in END[rec].items():
        if not lo<=t-cur<hi or abs(t-cur)<=.03: continue
        s,a=map(int,key.split(":")); E=N[str(s)]; w=E["w"][a-1]; f=E["fs"][E["f"][a-1]] if "fs" in E else E; k=url[f["u"]]; z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4); D=len(L)*.02
        ev=[(int(p),V[v],n) for n in "ab" for p,v in zip(z[n+"t"],z[n+"k"]) if RED[v]]; out=[]; t0=min(t,cur)-.9; t1=min(D,max(t,cur)+.5)
        for j in range(int(t0*50),int(t1*50),2):
            if j<=round(cur*50)<j+2: out.append("‖")
            if j<=round(t*50)<j+2: out.append("◆")
            for p,ch,n in ev:
                if j<=p<j+2: out.append(ch+("ᵇ" if n=="b" else ""))
            if j<len(L): out.append(str(int(L[j:j+2].mean())))
        print(rec[:5],key,"end",cur,"->",t,"%+.2f"%(t-cur),"last word",w[-1],"file",round(D,1),QPC[s-1][a-1][-1],"/",QPC[s][0][0],"|"," ".join(out)[:760])
