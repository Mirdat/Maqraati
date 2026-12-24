"""quiet.py rec...: borders beside which there is a clearly better quiet place between the last letter heard of the ayah before and the first one heard of the ayah"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
ND=os.environ.get("ND","/tmp/rl"); R_=float(os.environ.get("RATIO","1.5")); ADD=float(os.environ.get("ADD","12")); OUT=os.environ.get("OUT","quiet")
def match(h,t,f,frm,to,first):
    """time of the first (last) letter of f in the letters h heard between frm and to; None if fewer than 3 in a row are right"""
    i0,i1=np.searchsorted(t,frm),np.searchsorted(t,to); H=h[i0:i1]; T=t[i0:i1]; best=(0,None)
    if first:
        for off in range(0,3):                                      # one or two letters of the beginning may be missing
            for i in range(len(H)):
                n=0
                while off+n<len(f) and i+n<len(H) and H[i+n]==f[off+n]: n+=1
                if n-.5*off>best[0]: best=(n-.5*off,(float(T[i]),off,n))
        return best[1] if best[0]>=min(3,len(f)) else None
    for off in range(0,3):
        for i in range(len(H)-1,-1,-1):
            n=0
            while off+n<len(f) and i-n>=0 and H[i-n]==f[len(f)-1-off-n]: n+=1
            if n-.5*off>best[0]: best=(n-.5*off,(float(T[i]),off,n))
    return best[1] if best[0]>=min(3,len(f)) else None
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]; no=[]; n_=0
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1 or (s,a-1) in MUQ and 0: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or not -.05<g[0]-pv[1]<.6 or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            n_+=1; g0=g[0]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-6:]
            A=[match(h,t,f,g0-1.2,g0+4,True) for h,t in H]; B=[match(h,t,l,g0-4,g0+1.0,False) for h,t in H]
            A=[x for x in A if x]; B=[x for x in B if x]
            if not A: no.append((s,a,g0)); 
            tf=min(x[0]-.12*x[1] for x in A) if A else g0+.6
            tl=min(x[0]+.12*x[1] for x in B) if B else g0-.6
            i0=int((min(tl-.3,g0-.1))*50); i1=int(max(tf+.02,g0+.1)*50); i0=max(0,i0); i1=min(len(e),i1)
            if i1-i0<8: continue
            hi=np.percentile(e[max(0,i0-250):i1+250],80); th=hi-.42*min(ty,40); v=e[i0:i1]<th; S=[]; j=0
            while j<len(v):
                if v[j]:
                    q=j
                    while q+1<len(v) and (v[q+1] or v[q+2:q+4].any()): q+=1
                    x=e[i0+j:i0+q+1]; S.append((float(np.maximum(th-x,0).sum()),i0+j,i0+q+1,float(hi-x.min()))); j=q+1
                else: j+=1
            if not S: continue
            c=g0*50; me=[x for x in S if x[1]-8<=c<=x[2]+8]; best=max(S); m0=max(me) if me else (0,0,0,0)
            if best is not m0 and best[0]>R_*m0[0]+ADD : out.append((round(best[0]/max(1,m0[0]),1),s,a,g0,"cut in",round(m0[1]*.02,2),round(m0[2]*.02,2),int(m0[3]),"better",round(best[1]*.02,2),round(best[2]*.02,2),int(best[3]),"letters",round(tl,2),round(tf,2)))
    return ty,n_,out,no
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,n,o,no=scan(rec); o.sort(key=lambda x:-x[0]); json.dump([o,no],open(f"/tmp/rl/out/{OUT}_{rec}.json","w"))
        print(rec,"typ",ty,"borders",n,"better place beside",len(o),"| beginning not heard",len(no),flush=True)
        for x in o[:int(os.environ.get("TOP","5"))]: print("    ",*x)
