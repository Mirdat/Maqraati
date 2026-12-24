"""firstjn.py rec...: the same as firstlet.py for the borders inside joined groups: time from the border to the first letter of the ayah"""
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
            g=E["segs"][a-1]; w=E["w"][a-1]; pw=E["w"][a-2]; f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; g0=g[0]; A=[]
            for h,t in H:
                x=match(h,t,f,max(g0-1.8,pw[-1]+.15),g0+3,True); A.append(None if x is None else (round(x[0],2),x[1],x[2]))
            v=[x[0]-.12*x[1] for x in A if x and x[1]<=1]
            if not v: continue
            O.append((round(min(v)-g0,2),round(max(v)-g0,2),s,a,g0,J[0],J[1],A))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); O.sort(); json.dump(O,open(f"/tmp/rl/out/fj_{rec}.json","w")); D=np.array([x[1] for x in O] or [0])
        h=[int(((D>=a)&(D<b)).sum()) for a,b in ((-9,-.6),(-.6,-.3),(-.3,-.1),(-.1,.02),(.02,.1),(.1,.2),(.2,.3),(.3,.5),(.5,.8),(.8,1.2),(1.2,9))]
        if len(O)>1: print(rec,"joined borders",len(O),"(both listeners) letter after the border",h,flush=True)
