"""rbv.py rec/s:a@t0-t1 ...: silences, letters and our words together"""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
import re
Cx={}
for q in sys.argv[1:]:
    m=re.match(r"(\w+)/(\d+):(\d+)@([\d.]+)-([\d.]+)",q); r,s,a,t0,t1=m[1],int(m[2]),int(m[3]),float(m[4]),float(m[5])
    if r not in Cx: Cx[r]=(json.load(open(f"{ND}/new_{r}.json")),files(data(r)),json.load(open(RF)).get(r,{}).get("typ",16.0))
    N,F,ty=Cx[r]; k=next(k for k,(u,d,ay) in enumerate(F) if (s,a) in [tuple(x) for x in ay]); X=File(r,k,F,N); S=[x for x in silences(X.e,ty,.3) if x[1]>t0 and x[0]<t1]
    print("==",q,"typ",ty)
    E=[(round(x,2),f"⟦{x:.2f}–{y:.2f}⟧") for x,y in S]
    print("  silences"," ".join(y for _,y in E)); print("  ours"," ".join(f"{X.W[w][1]}.{X.W[w][2]+1}{WORDS[X.W[w][0]-1][X.W[w][1]-1][X.W[w][2]] if 0 else ''}@{t}" for t,w in X.ev if t0<=t<=t1))
    for n,(h,t) in zip("ab",X.H):
        z=np.load(f"/tmp/rl/lab2/{r}/{k}.npz"); tt=z[n+"t"]*.02; c=z[n+"k"]; o=""; si=0
        for x,y in zip(c,tt):
            if not t0<=y<=t1 or not RED[int(x)]: continue
            while si<len(S) and S[si][1]<=y+.02: o+=f" |{S[si][1]:.1f}| "; si+=1
            o+=V[int(x)]
        print("  ",n,o)
