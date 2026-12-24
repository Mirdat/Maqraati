import sys;sys.path.insert(0,"/tmp/rl")
from make import *
rec=sys.argv[1]; only=[int(v) for v in sys.argv[2].split(",")]; D,N,I=make(rec,only); n=0; Df=[]
for k,v in I["HH"].items():
    if len(v)<3: continue
    h=v[0]
    for s,a in I["F"][k][2]:
        o,w=D[str(s)]["w"][a-1],N[str(s)]["w"][a-1]; inj=False
        x,y=evs(D[str(s)],a),evs(N[str(s)],a)
        if [q for _,q in x]!=[q for _,q in y]: continue
        for i,((t0,q),(t1,_)) in enumerate(zip(x,y)):
            if abs(t0-t1)>.4:
                n+=1; Df.append(t1-t0)
                if n<=int(sys.argv[3]):
                    lo,hi=min(t0,t1)-1.2,max(t0,t1)+1.2; r=" ".join(f"{V[h.rk[j]]}{h.rt[j]:.2f}" for j in range(len(h.rt)) if lo<=h.rt[j]<=hi and RED[h.rk[j]]); dv=h.dv[int(lo*50):int(hi*50)]; bar="".join("▁▂▃▄▅▆▇█"[min(7,max(0,int((v_-dv.max()+32)/4)))] for v_ in dv[::4])
                    print(f"{s}:{a} word {q} {QPC[s-1][a-1][q]} old {t0} new {t1:.2f} | {r} | {bar} from {lo:.2f}")
print("moved",n,"later",sum(1 for d in Df if d>0),"earlier",sum(1 for d in Df if d<0), "median",np.median(np.abs(Df)))
