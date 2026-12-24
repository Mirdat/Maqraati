"""dt.py rec...: time from the last letter of an ayah to the first letter of the next one (both listeners), for the borders that are not joined"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl")
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; pv=E["segs"][a-2]; w=E["w"][a-1]; pw=E["w"][a-2]
            if not g or not pv or not w or not pw or "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            J=any(j[0]<a<=j[1] for j in E.get("jn",[])); g0,p1=g[0],pv[1]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-6:]
            D=[]
            for h,t in H:
                A=match(h,t,f,g0-1.6,g0+4,True); B=match(h,t,l,p1-4,p1+1.5,False)
                if A and B and A[1]<=1 and B[1]<=1 and A[0]>B[0]: D.append((round(A[0]-.12*A[1]-B[0]-.12*B[1],2),round(B[0],2),round(A[0],2)))
            if not D: O.append((None,s,a,p1,g0,J,None)); continue
            x=min(D); i0,i1=int(x[1]*50),int(x[2]*50)+1; O.append((x[0],s,a,p1,g0,J,x,round(float(e[i0:i1].min()),1),round(float(np.percentile(e[max(0,i0-250):i1+250],80)),1)))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); json.dump(O,open(f"/tmp/rl/out/dt_{rec}.json","w")); S=np.array([x[0] for x in O if not x[5] and x[0] is not None]); J=np.array([x[0] for x in O if x[5] and x[0] is not None]); b=(0,.2,.4,.6,.8,1,1.2,1.5,2,3,5,99)
        h=lambda X:[int(((X>=p)&(X<q)).sum()) for p,q in zip(b,b[1:])]
        print(rec,"not joined",len(S),h(S),"joined",len(J),h(J),"?",sum(x[0] is None for x in O),flush=True)
