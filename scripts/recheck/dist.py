"""dist.py rec...: time between the last letter heard of the ayah before and the first one heard of the ayah, for the borders called a stop and the joined ones"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl")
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
            if not g or not w or not pv or not pw or not -.05<g[0]-pv[1]<.6: continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None); g0=g[0]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:5]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-5:]
            best=None
            for h,t in H:                              # last letters followed directly by the first ones
                i0,i1=np.searchsorted(t,g0-2.2),np.searchsorted(t,g0+2.2); x=h[i0:i1]; tt=t[i0:i1]; pat=l[-3:]+f[:3]
                for i in range(len(x)-len(pat)+1):
                    if list(x[i:i+len(pat)])==pat:
                        D=float(tt[i+3]-tt[i+2]); y=(abs(float(tt[i+2])-g0),round(D,2),round(float(tt[i+2]),2),round(float(tt[i+3]),2))
                        if best is None or y[1]<best[1]: best=y
            if best is None: continue
            i,j=int(best[2]*50),int(best[3]*50)+1; hi=np.percentile(e[max(0,i-250):j+250],80); q=e[i:j]; ql=(q<hi-.45*ty).sum()*.02
            O.append((best[1],s,a,g0,best[2],best[3],round((hi-q.min())/ty,2),round(float(ql),2),1 if J else 0))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); O.sort(); json.dump(O,open(f"/tmp/rl/out/dist_{rec}.json","w")); S=np.array([x[0] for x in O if not x[8]] or [9]); J=np.array([x[0] for x in O if x[8]] or [0])
        h=lambda X:[int(((X>=a)&(X<b)).sum()) for a,b in ((0,.1),(.1,.2),(.2,.3),(.3,.4),(.4,.5),(.5,.6),(.6,.8),(.8,1.2),(1.2,9))]
        print(rec,"typ",ty,"stops",len(S),h(S),"joined",len(J),h(J),flush=True)
