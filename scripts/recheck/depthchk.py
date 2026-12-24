"""depthchk.py rec...: for every border the deepest .16 s between the end of the ayah before and the first letter of the ayah, in parts of the usual depth of a stop there;
prints the borders called a stop that are hardly quiet (LO) and the joined ones that are very quiet (HI)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl"); LO=float(os.environ.get("LO",".45")); HI=float(os.environ.get("HI",".85")); W=int(float(os.environ.get("WIN",".16"))*50)
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); S=[]; J=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.maximum(z["dv"].astype(float),z["db"].astype(float)-4); m_=np.convolve(e,np.ones(W)/W,"valid"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw: continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            jn=any(j[0]<a<=j[1] for j in E.get("jn",[])); g0=g[0] if not jn else w[0]
            if not jn and not -.05<g0-pv[1]<30: continue
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-6:]
            A=[x for x in (match(h,t,f,g0-1.2,g0+4,True) for h,t in H) if x]; B=[x for x in (match(h,t,l,g0-4,g0+1.0,False) for h,t in H) if x]
            tf=min(x[0]-.12*x[1] for x in A) if A else g0+.5; tl=min(x[0]+.12*x[1] for x in B) if B else min(pv[1],g0)-.4
            lo=min(tl-.1,g0-.1,pv[1]); i0=max(0,int(lo*50)); i1=min(int(max(tf,g0+.1)*50),len(e))
            if i1-i0<W+1: i0=max(0,i1-W-1)
            hi=np.percentile(e[max(0,i0-250):i1+250],80); q=i0+int(np.argmin(m_[i0:i1-W+1])); D=(hi-m_[q])/ty
            (J if jn else S).append((round(float(D),2),s,a,round(g0,2),round(q*.02+W*.01,2)))
    return ty,S,J
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,S,J=scan(rec); S.sort(); J.sort(reverse=True); json.dump([S,J],open(f"/tmp/rl/out/depth_{rec}.json","w"))
        x=np.array([v[0] for v in S]); y=np.array([v[0] for v in J] or [0])
        print(rec,"typ",ty,"stops",len(S),"depth 0.1,1,5,50 %",np.percentile(x,[.1,1,5,50]).round(2).tolist(),"under",LO,int((x<LO).sum()),"| joined",len(J),"50,95,99 %",np.percentile(y,[50,95,99]).round(2).tolist(),"over",HI,int((y>HI).sum()),flush=True)
