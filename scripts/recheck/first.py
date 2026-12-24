"""first.py rec...: last look at every border in new_<rec>.json: a border that lies in the held end of an ayah moves to the quiet after it; long silences at the beginning go; the first word begins with the voice. Prints; WRITE=1 writes."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from st import late
_src=open("/tmp/rl/hand.py").read(); _d={"os":os,"np":np,"json":json}; exec(_src[_src.index("def frames_of"):_src.index("def lcs")],_d); frames_of,bytes_of=_d["frames_of"],_d["bytes_of"]
MOVE={("shatri",18,24),("sudais",42,6),("tunaiji",23,107),("rajih_khallad",48,10)}|{("ranjdar",s_,a_) for s_,a_ in ((2,203),(4,20),(8,48),(13,38),(15,65),(33,44),(38,34),(41,50),(55,16),(55,40),(55,50),(72,6),(76,31))}
BORDER={("ranjdar",2,153):1088.84,("ranjdar",4,20):214.52,**{("ayyub",s_,a_):t_ for s_,a_,t_ in ((2,271,5717.18),(3,70,1196.88),(4,105,2220.34),(12,107,1937.15),(12,109,1968.2),(17,110,1473.56),(33,7,114.66),(34,43,643.92),(37,75,373.14))},("sudais",29,47):646.96,("husary_mlm",4,17):(1010.9,1014.2)}      # (heard and looked at)
KEEP={("minshawi_mjw",15,50),("minshawi_mjw",56,76)}
for rec in sys.argv[1:]:
    P=f"/tmp/rl/new_{rec}.json"; N=json.load(open(P)); F=files(data(rec)); RU=json.load(open(RF)).get(rec,{}); sh=[]; fw=[]; tr=[]; en=[]; skip=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        ty=min(RU.get("per",{}).get(str(k),RU.get("typ",16.0)),RU.get("typ",16.0)); e=None; at=None
        for s,a in ay:
            E=N[str(s)]
            if E.get("fs"): continue
            g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if e is None: z=np.load(p); raw=np.maximum(z["dv"].astype(float),z["db"].astype(float)-4); e=np.convolve(raw,np.ones(5)/5,"same"); rt=[(z[n+"t"]*.02,z[n+"k"]) for n in "ab"]
            J=next((j for j in E.get("jn",[]) if j[0]==a),None); R=J[2] if J and len(J)>2 else (E["r"][a-1] if not J and E.get("r") and E["r"][a-1] else None)
            old=list(g); f=min(t for t,q in R if q>=0) if R else w[0]; f0=f; nx=w[1] if len(w)>1 else (E["w"][a][0] if J and a<len(E["w"]) and E["w"][a] else g[1])
            if a>1:
                pv=E["segs"][a-2]; i0=int(g[0]*50); i1=int(min(f+.35,nx-.05)*50); hi=np.percentile(e[max(0,i0-200):i1+200],80)
                if (rec,s,a) in BORDER:
                    B_=BORDER[(rec,s,a)]; B_=B_ if isinstance(B_,tuple) else (B_,B_)
                    if abs(g[0]-B_[1])>6: raise SystemExit(f"border by hand far away: {rec} {s}:{a} {g} {B_}")
                    pv[1],g[0]=B_; f=g[0]+(.04 if B_[0]==B_[1] else .4); i0=int(g[0]*50); sh.append((0,f"{s}:{a}","by hand",g[0]))
                elif pv and -.05<g[0]-pv[1]<.25 and i1-i0>=8 and (rec,s,a) not in KEEP:      # 1. the border
                    s0=e[i0:i0+4].mean(); v=e[i0:i1]; j=int(np.argmin(v)); mn=v[j]
                    if hi-s0<=(.6 if (rec,s,a) in MOVE else .45)*min(ty,30) and s0-mn>=8:
                        th=mn+.3*(s0-mn); o=int(np.argmax(v<=th)); q=j
                        while q<len(v)-1 and v[q+1]<mn+.4*(s0-mn): q+=1
                        lt=max(int((E["w"][a-2][-1])*50),i0-25); d1=e[lt:i0+1].min() if i0>lt else s0
                        B=[int(RED[x]) for x in [c_ for c_ in LETTERS(s,a)[:3]]] if "LETTERS" in globals() else []
                        nb=(i0+o)*.02
                        first=[c_ for q_ in range(min(2,len(w))) for c_ in letters((s,a,q_))][:6]; last=[c_ for q_ in range(len(E["w"][a-2])) for c_ in letters((s,a-1,q_))][-5:]
                        def begun(t,c):                        # were the first letters of this ayah written before the quiet?
                            h_=[int(RED[x]) for x in c[(t>=g[0]-.12)&(t<nb+.08)] if RED[x]]; best=0
                            for i_ in range(len(h_)):
                                n_=0
                                while i_+n_<len(h_) and n_<len(first) and h_[i_+n_]==first[n_]: n_+=1
                                if n_>best and h_[i_:i_+n_]!=last[-n_:]: best=n_
                            return best
                        bg=[begun(t,c) for t,c in rt]
                        if (min(bg)>=1 or max(bg)>=2 or rec=="ranjdar") and (rec,s,a) not in MOVE: skip.append((f"{s}:{a}",round(g[0],2),round(nb,2),bg,["".join(V[x] for x in c[(t>=g[0]-.3)&(t<nb+.15)]) for t,c in rt])); o=0
                        if o*.02>=.1 and mn<d1-3:
                            H=["".join(V[x] for x in c[(t>=g[0]-.3)&(t<nb+.15)]) for t,c in rt]
                            sh.append((round(o*.02,2),f"{s}:{a}",round(g[0],2),round(nb,2),"voice from",round((i0+q)*.02,2),"f",f,int(hi-s0),int(hi-d1),int(hi-mn),"LATE" if late(s,a) else "",H))
                            pv[1]=r2(max(pv[1],nb)); g[0]=r2(nb)
                if f<g[0]+.02: f=min(g[0]+.02,nx-.04)
                # 2. the voice
                i0=int(g[0]*50); i1=int(min(max(f+.6,g[0]+1.2),nx+.3,g[1])*50); lo=hi-.5*min(ty,30); n0=float(np.median(e[i0:i0+15])); dry=RU.get('typ',16.0)>=25 and n0<hi-30; lo=min(lo,n0+.55*(hi-n0)) if dry else lo; on=next((i for i in range(i0,i1) if e[i]>=lo and (e[i:i+8]>=lo).mean()>.8 and (i>i0 or e[i0]>=lo)),None)
                if on is not None:
                    on*=.02; soft=n0+.35*(hi-n0) if dry else hi-max(.5*min(ty,30),min(24.0,.62*ty)); on2=next((i for i in range(i0,int(on*50)+1) if (raw[i:i+5]>=soft).all()),int(on*50))*.02
                    if on2-g[0]>1.2 and RU.get('typ',16.0)>=25: g[0]=r2(on2-.4); tr.append((round(on2-old[0],2),f"{s}:{a}",old[0],g[0]))
                    loud0=e[int(g[0]*50)]>=lo
                    q=0; quietin=False
                    for i in range(int(on*50),int(f*50)):
                        q=q+1 if e[i]<lo else 0
                        if q>=15: quietin=True; break
                    if f-on>.2 and not quietin and not (loud0 and on-g[0]<.06 and hi-e[int(g[0]*50):int(f*50)+1].min()>.7*min(ty,30)): f=on+.02
            if f!=f0:
                f=r2(min(max(f,g[0]+.02),nx-.04)); fw.append((round(f-f0,2),f"{s}:{a}")); w[0]=f if abs(w[0]-f0)<.02 or w[0]>f and not R else w[0]
                if R:
                    for x in R:
                        if x[0]==f0 and x[1]>=0: x[0]=f; break
            if g!=old or f!=f0:
                if w[0]<g[0]: w[0]=r2(g[0]+.02)
                if E.get("b") and g!=old:
                    at=at or frames_of(rec,k,F)
                    if at:
                        E["b"][a-1]=bytes_of(at,g)
                        if a>1 and E["segs"][a-2]: E["b"][a-2]=bytes_of(at,E["segs"][a-2])
    sh.sort(reverse=True); fw.sort(); tr.sort(reverse=True)
    print(f"{rec} typ {RU.get('typ')} | borders moved {len(sh)} | first word earlier {sum(x[0]<0 for x in fw)} later {sum(x[0]>0 for x in fw)} | silence cut {len(tr)}",flush=True)
    if os.environ.get("SHOW"):
        for x in sh[:int(os.environ["SHOW"])]: print("    border",*x)
        if skip: print("    left",*skip[:int(os.environ["SHOW"])],sep="\n        ")
        print("    words",fw[:6],fw[-4:]); print("    silence",tr[:8])
    if os.environ.get("WRITE"): json.dump(N,open(P,"w"),ensure_ascii=False,separators=(",",":"))
