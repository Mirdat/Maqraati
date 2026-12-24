"""tailvoice.py rec...: borders after which letters of the last word of the ayah before are still heard, with a voice under them (a long closure within the last word was taken for the stop: dhik|rii, ash|qaa)
and borders before which the first letters of the ayah are heard after a quiet place (fat|taquu)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
ND=os.environ.get("ND","/tmp/rl")
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); A=[]; B=[]; n_=0
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((t[m],RED[c][m].astype(int)))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            n_+=1; c0=pv[1]; c1=g[0]; f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:7]; li=len(pw)-1
            while li>0 and not letters((s,a-1,li)): li-=1
            l=[int(c_) for c_ in letters((s,a-1,li))]
            if len(l)<2 or len(f)<3: continue
            i0,i1=max(0,int((c0-2)*50)),int((c1+3)*50); hi=np.percentile(e[max(0,i0-150):i1+150],80); lo=hi-max(8,.35*min(ty,40))
            for (t,c) in H:
                j0=np.searchsorted(t,c0-.02); j1=np.searchsorted(t,c1+3.5); h=list(c[j0:j1]); tt=list(t[j0:j1]); best=(0,None)
                for i in range(min(6,len(h))):
                    m=0
                    while m<len(f) and i+m<len(h) and h[i+m]==f[m]: m+=1
                    if m>best[0]: best=(m,i)
                    if m>=3: break
                if best[0]<2 or best[1] in (None,0): continue
                x=h[:best[1]]; tx=tt[:best[1]]
                # the letters that come before the first letter of the ayah: do they end the last word?
                for q in range(len(x),0,-1):
                    if x[:q]==l[-q:]: break
                else: continue
                T=tx[0]; a0=int(c0*50); a1=int((T+.02)*50)
                if a1-a0<3: continue
                v=e[a0:a1]; mn=int(np.argmin(v)); 
                if v[mn:].max()>=lo and v[mn:].max()-v[mn]>=max(8,.25*min(ty,40)): A.append((s,a,round(c0,2),round(c1,2),"".join(V[y] for y in x),round(T,2))); break
            for (t,c) in H:                                       # first letters before the cut, after a quiet place
                j0=np.searchsorted(t,c0-1.6); j1=np.searchsorted(t,c1+3.0); h=list(c[j0:j1]); tt=list(t[j0:j1]); ok=None
                for i in range(len(h)):
                    m=0
                    while m<len(f) and i+m<len(h) and h[i+m]==f[m]: m+=1
                    if m>=min(4,len(f)): ok=i; break
                if ok is None or tt[ok]>c1+.02: continue
                T=tt[ok]; q0=int((T-.55)*50); q1=int(c1*50); v=e[max(0,q0):q1]
                if len(v)<4: continue
                pk=int(np.argmax(v[len(v)//4:]))+len(v)//4; mn=v[:pk+1].min()
                if v[pk]-mn>=max(6,.2*min(ty,40)): B.append((s,a,round(c1,2),round(T,2),int(v[pk]-mn))); break
    return ty,n_,A,B
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,n,A,B=scan(rec); json.dump([A,B],open(f"/tmp/rl/out/tv_{rec}.json","w")); print(rec,"typ",ty,"n",n,"end after the cut",len(A),[f"{x[0]}:{x[1]}@{x[2]}{x[4]}" for x in A][:12],"| beginning before the cut",len(B),[f"{x[0]}:{x[1]}@{x[2]}" for x in B][:12],flush=True)
