"""python3 bd.py rec s:a ... : the border between ayah a-1 and a: loudness curve, letters, decision"""
import sys;sys.path.insert(0,"/tmp/rl")
from build import *
rec=sys.argv[1]; load_rule(rec); D=data(rec); F=files(D); print({k:v for k,v in RULES[rec].items() if k!="per"})
for x in sys.argv[2:]:
    s,a=map(int,x.split(":"))
    for k,(u,d,ay) in enumerate(F):
        if (s,a) in ay: break
    h=Heard(rec,k,ay); O,PH,U=run(h); snd=Sound(h)
    ti=[(o,p) for o,p in zip(O[1:],O) if h.W[o.w][:2]==(s,a) and h.W[p.w][:2]!=(s,a)]
    print(rec,x,"file typ",RULES[rec].get("per",{}).get(str(k)))
    for o,p in ti[:3]:
        q=quiet(h.dv,int(p.te/.02),int(o.t/.02)+1); typ=RULES[rec].get("per",{}).get(str(k),RULES[rec].get("typ",16.0))
        print("  ",h.W[p.w],"te",round(p.te,2),"->",h.W[o.w],"t",round(o.t,2),"quiet",q,"tlow",round(tlow(h,p.te,o.t,typ),2),"stopped",round(stopped(h,p,o,q),2),"same phrase" if p.ph==o.ph else "cut", "pause",[round(v,2) for v in snd.pause(p.te,o.t)])
        i0=int((p.te-.6)*50);i1=int((o.t+.5)*50); print("     dv",i0*.02," ".join(str(int(v)) for v in h.dv[i0:i1])); print("     letters",[(V[h.rk[i]] if h.rk[i]<63 else "#",round(float(h.rt[i]),2)) for i in range(len(h.rt)) if p.te-1.5<h.rt[i]<o.t+1.5])
