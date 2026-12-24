"""island.py rec...: short sounds that stand alone in the pause between two ayahs (a breath, the tail of an amen, a cough): between two quiet places, without a letter of either ayah"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl"); Q_=json.load(open("/home/claude/maqraati/quran.json"))["t"]
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; g0=g[0]
            A=[x for x in (match(h,t,f,g0-.3,g0+5,True) for h,t in H) if x]
            tf=min(x[0]-.12*x[1] for x in A) if A else w[0]+.2
            lo=max(int((pw[-1]+.15)*50),int((g0-2.5)*50)); hi_=int(min(tf+.05,g0+4)*50); R=e[lo:hi_]
            if len(R)<30: continue
            hi=np.percentile(e[max(0,lo-250):hi_+250],80); qd=hi-.55*min(ty,40); on=hi-(7 if ty<26 else .5*min(ty,34)); v=R<qd; Qs=[]; j=0
            while j<len(v):
                if v[j]:
                    q=j
                    while q+1<len(v) and v[q+1]: q+=1
                    if q-j+1>=6: Qs.append((j,q+1))
                    j=q+1
                else: j+=1
            for x,y in zip(Qs,Qs[1:]):
                m=R[x[1]:y[0]]
                if 3<=len(m)<=45 and m.max()>=on:
                    t0,t1=(lo+x[1])*.02,(lo+y[0])*.02
                    let=["".join(V[c] if c<len(V) else "؟" for c in h[(t>=t0)&(t<t1+.12)]) for h,t in H]
                    O.append((s,a,round(g0,2),round(t0,2),round(t1,2),int(hi-m.max()),let,"۞" if Q_[s-1][a-1].startswith("۞") else "",round(tf,2),round((lo+x[0])*.02,2),round((lo+y[1])*.02,2)))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); json.dump(O,open(f"/tmp/rl/out/island_{rec}.json","w")); print(rec,"typ",ty,"islands",len(O),"before the cut",sum(x[4]<=x[2]+.05 for x in O),"after",sum(x[3]>=x[2]-.05 for x in O),"۞",sum(bool(x[7]) for x in O),flush=True)
