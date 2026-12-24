import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same")
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; pv=E["segs"][a-2]
            if not g or not pv or "fs" in E: continue
            J=any(j[0]<a<=j[1] for j in E.get("jn",[])); gap=g[0]-pv[1]; c=int(g[0]*50); hi=float(np.percentile(e[max(0,c-250):c+250],80)); i0,i1=int((pv[1]-.35)*50),int((g[0]+.5)*50)+1; lo=float(e[max(0,i0):i1].min()) if i1>i0 else 0
            O.append((round(hi-lo,1),round(gap,2),s,a,pv[1],g[0],J,round(hi,1),round(lo,1)))
    b=(0,5,10,15,18,20,22,24,26,28,30,35,40,50,60,70,99); h=lambda X:[sum(p<=x[0]<q for x in X) for p,q in zip(b,b[1:])]
    print(rec); print("  gap      ",h([x for x in O if not x[6] and x[1]>.01])); print("  no gap   ",h([x for x in O if not x[6] and x[1]<=.01])); print("  joined   ",h([x for x in O if x[6]])); json.dump(O,open(f"/tmp/tmg_{rec}.json","w"))
print(b)
