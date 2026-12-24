"""are the byte places of the new cuts in line with those of the present data (same files)?"""
import sys;sys.path.insert(0,"/tmp/rl")
from st import *
for rec in sys.argv[1:]:
    D=json.load(open(f"/tmp/rl/base/{rec}.json"));N=json.load(open(f"/tmp/rl/new_{rec}.json"));bad=[];n=0
    if not any(e.get("b") for s,e in D.items() if s.isdigit()): print(rec,"plays from the whole file"); continue
    K={u:k for k,(u,d,a) in enumerate(files(D))}
    for s in N:
        if not s.isdigit(): continue
        o,e=D[s],N[s]; f=lambda E,i:(E["fs"][E["f"][i]] if "fs" in E else E)["u"]
        P=collections.defaultdict(list)
        for i,b in enumerate(o.get("b") or []):
            if b: P[f(o,i)].append((b[2],b[0]))
        for i,b in enumerate(e.get("b") or []):
            if not b: 
                if e["segs"][i]: bad.append((s,i+1,"no bytes"))
                continue
            L=sorted(P[f(e,i)]); n+=1
            if len(L)<2: continue
            t,y=np.array([x[0] for x in L]),np.array([x[1] for x in L]); g=np.interp(b[2],t,y); rate=(y[-1]-y[0])/max(1e-6,t[-1]-t[0])
            if t[0]<=b[2]<=t[-1] and abs(b[0]-g)/max(rate,1)>.35: bad.append((s,i+1,round((b[0]-g)/rate,2)))
            z=(b[1]-b[0])/max(rate,1); want=e["segs"][i][1]-b[2]
            if z<want-.3: bad.append((s,i+1,"too few bytes",round(z,1),round(want,1)))
    print(rec,"ayahs",n,"bad",len(bad),bad[:8])
