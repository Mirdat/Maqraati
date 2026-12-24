"""bump2.py rec...: of the bumps of voice before a cut (bump.py) those under which the first letter of the ayah was written"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl")
for rec in sys.argv[1:]:
    O=json.load(open(f"/tmp/rl/out/bump_{rec}.json")); N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); Z={}; out=[]
    key={(s,a):k for k,(u,d,ay) in enumerate(F) for s,a in ay}
    for x in O:
        s,a,c1,on=x[1],x[2],x[3],x[4]; k=key[(s,a)]
        if k not in Z:
            z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); H=[]
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
            Z[k]=(np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"),H)
        e,H=Z[k]; E=N[str(s)]; w=E["w"][a-1]
        f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(len(E["w"][a-2])) for c_ in letters((s,a-1,q))][-8:]
        if any(l[i:i+3]==f[:3] for i in range(len(l)-2)): continue           # the ayah before ends with the same word
        T=[]
        for h,t in H:
            r=None; i0,i1=np.searchsorted(t,on-.1),np.searchsorted(t,c1+3)
            for i in range(i0,i1):
                m=0
                while m<len(f) and i+m<len(h) and h[i+m]==f[m]: m+=1
                if m>=min(4,len(f)): r=float(t[i]); break
            T.append(r)
        v=[q for q in T if q is not None]
        if not v: continue
        t1=min(v); ci=int(c1*50); pk=e[int(on*50):ci+1].max(); j=ci
        dipi=ci+int(np.argmin(e[ci:ci+20])); 
        j=dipi
        while j<dipi+60 and j<len(e)-4 and not (e[j:j+3]>=max(pk-6,e[dipi]+5)).all(): j+=1
        nx=j*.02                                                            # the next strong sound after the cut
        if t1-on<=.34 and t1<=nx+.03 and t1-c1<.3: out.append((round(t1-on,2),s,a,c1,on,round(nx,2),[None if q is None else round(q,2) for q in T]))
    json.dump(out,open(f"/tmp/rl/out/bump2_{rec}.json","w")); print(rec,"typ",ty,"syllables before the cut",len(out),flush=True)
