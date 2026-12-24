import sys; sys.path.insert(0,"/tmp/rl")
from make import *
for q in sys.argv[1:]:
    rec,x=q.split("/"); s,a=map(int,x.split(":")); D=data(rec); F=files(D); k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4); E=json.load(open(f"/tmp/rl/new_{rec}.json"))[str(s)]; b=E["w"][a][0]
    t0,t1=b-1.6,b+1.0; out=[]
    for n in "ab":
        t,c=z[n+"t"]*.02,z[n+"k"];m=(t<t1)&(t>=t0); out.append(n+": "+" ".join(f"{V[v]}{x:.2f}" for x,v in zip(t[m],c[m]) if RED[v]))
    print("==",q,QPC[s-1][a-1][-1],"|",QPC[s-1][a][0],"border",round(b,2)); print("   ",*[o[:260] for o in out],sep="\n    "); print("    .04 s:"," ".join(("|" if abs(j*.02-b)<.02 else "")+str(int(L[j:j+2].mean())) for j in range(int(t0*50),int(t1*50),2)))
