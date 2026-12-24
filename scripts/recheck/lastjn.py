"""lastjn.py rec...: borders inside joined groups after which the last letters of the ayah before are still heard (the border is too early)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl")
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None)
            if not J: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pw=E["w"][a-2]; g0=g[0]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-6:]
            A=[];B=[]
            for h,t in H:
                x=match(h,t,f,g0-1.2,g0+3,True); y=match(h,t,l,max(g0-3,pw[0]),g0+2.2,False)
                A.append(None if x is None or x[1]>1 else round(x[0]-.12*x[1],2)); B.append(None if y is None or y[1]>1 else round(y[0]+.12*y[1],2))
            a_=[x for x in A if x is not None]; b_=[x for x in B if x is not None]
            if not b_: O.append((None,s,a,g0,J[0],J[1],A,B)); continue
            # pairs of the same listener must be in order
            O.append((round(min(b_)-g0,2),s,a,g0,J[0],J[1],A,B))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); json.dump(O,open(f"/tmp/rl/out/lj_{rec}.json","w")); D=np.array([x[0] for x in O if x[0] is not None] or [0])
        h=[int(((D>=a)&(D<b)).sum()) for a,b in ((-9,-1),(-1,-.5),(-.5,-.2),(-.2,-.05),(-.05,.05),(.05,.1),(.1,.15),(.15,.2),(.2,.3),(.3,.5),(.5,9))]
        if len(O)>1: print(rec,"joined",len(O),"last letter after the border",h,"not heard",sum(x[0] is None for x in O),flush=True)
