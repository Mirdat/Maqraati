"""the border between the basmala and the first ayah in every surah"""
import sys;sys.path.insert(0,"/tmp/rl")
from build import *
for rec in sys.argv[1:]:
    load_rule(rec);D=data(rec);F=files(D);T=[];no=[]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz"): continue
        h=Heard(rec,k,ay);O=occs(h);snd=Sound(h);typ=RULES[rec].get("per",{}).get(str(k),RULES[rec].get("typ",16.0))
        for S in sorted({q[0] for q in h.W if q[1]==0}):
            i=[j for j,o in enumerate(O) if h.W[o.w][0]==S and h.W[o.w][1]==0]
            if not i: no.append(S);continue
            i=i[-1]
            if i+1>=len(O): continue
            x,y=O[i],O[i+1];q=quiet(h.dv,int(x.te/.02),int(y.t/.02)+1);T.append((round(float(stopped(h,x,y,q)),1),S,h.W[y.w][1:],"te",round(x.te,1),"t",round(y.t,1),"dip",[int(v[0]) for v in q],"tlow",round(tlow(h,x.te,y.t,typ),2),"typ",typ))
    T.sort();print(rec,"openings",len(T),"no basmala heard",no,"joined",[t[1] for t in T if t[0]<=0]);[print("    ",t) for t in T[:int(16)]]
