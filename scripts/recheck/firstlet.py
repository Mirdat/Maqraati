"""firstlet.py rec...: time from the beginning of every piece to its first letter as heard (both listeners); letters are written .05-.22 s after the voice, so less than ~.15 s means that the voice began before the piece"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl")
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=[]; miss=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; g0=g[0]; A=[]
            pv=E["segs"][a-2] if a>1 else None; pw=E["w"][a-2] if a>1 else None; frm=max(g0-1.6,(pw[-1]+.25) if pw and pv and ("fs" not in E or E["f"][a-1]==E["f"][a-2]) else 0)
            for h,t in H:
                x=match(h,t,f,frm,g0+4,True); A.append(None if x is None else (round(x[0],2),x[1],x[2]))
            v=[x[0]-.12*x[1] for x in A if x]
            if not v: miss.append((s,a,g0)); continue
            O.append((round(min(v)-g0,2),s,a,g0,A[0],A[1],round(w[0]-g0,2)))
    return O,miss
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O,mi=scan(rec); O.sort(); json.dump([O,mi],open(f"/tmp/rl/out/fl_{rec}.json","w")); D=np.array([x[0] for x in O])
        h=[int(((D>=a)&(D<b)).sum()) for a,b in ((-9,-.3),(-.3,-.05),(-.05,.05),(.05,.12),(.12,.18),(.18,.24),(.24,.3),(.3,.4),(.4,.5),(.5,.6),(.6,1),(1,9))]
        print(rec,"n",len(O),"not heard",len(mi),h,flush=True)
