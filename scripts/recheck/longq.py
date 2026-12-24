"""longq.py rec...: long quiet stretches at the borders inside joined groups, measured against the loud parts of the 40 s around (a pause of many seconds spoils a measure taken near it)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
ND=os.environ.get("ND","/tmp/rl"); LIM=float(os.environ.get("LIM",".45")); DEP=float(os.environ.get("DEP","18"))
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same")
        for s,a in ay:
            E=N[str(s)]; J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None)
            if not J: continue
            g0=E["segs"][a-1][0]; w=E["w"][a-1]; pw=E["w"][a-2]; t0=pw[-1]; t1=w[1] if len(w)>1 else E["segs"][a-1][1]
            if len(J)>2:
                off=sum(len(E["w"][x-1]) for x in range(J[0],a)); i=[i for i,x in enumerate(J[2]) if x[1]==off and abs(x[0]-w[0])<.05]
                if i: t0=J[2][i[0]-1][0] if i[0] else t0; t1=J[2][i[0]+1][0] if i[0]+1<len(J[2]) else t1
            i0,i1=int(t0*50),int(t1*50); hi=np.percentile(e[max(0,i0-1000):i1+1000],88); v=e[i0:i1]<hi-DEP; best=(0,0,0); j=0
            while j<len(v):
                if v[j]:
                    q=j
                    while q+1<len(v) and (v[q+1] or v[q+2:q+4].any()): q+=1
                    best=max(best,(q+1-j,j,q+1)); j=q+1
                else: j+=1
            if best[0]*.02>=LIM: x=e[i0+best[1]:i0+best[2]]; O.append((round(best[0]*.02,2),s,a,J[0],J[1],g0,round((i0+best[1])*.02,2),round((i0+best[2])*.02,2),round(float(hi),1),round(float(x.min()),1),round(float(np.median(x)),1)))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); O.sort(reverse=True); json.dump(O,open(f"/tmp/rl/out/lq_{rec}.json","w")); print(rec,len(O),O[:6],flush=True)
