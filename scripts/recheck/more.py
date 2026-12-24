import sys;sys.path.insert(0,"/tmp/rl")
from fewer import *
rec=sys.argv[1]; D=data(rec); N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(D); R=runs(D,N,{q for _,_,ay in F for q in ay}); n=0; H={}
R=[r for r in R if r[3] and not r[2]]; import random; random.seed(int(sys.argv[3]) if len(sys.argv)>3 else 1); random.shuffle(R)
for s,a,x,m in sorted(R[:int(sys.argv[2])]):
    k=next(k for k,(u,d,ay) in enumerate(F) if (s,a) in ay)
    if k not in H: H[k]=Heard(rec,k,F[k][2])
    h=H[k]; lo=m[0][0]-1.5; hi=m[-1][0]+3.5; r="".join(V[h.rk[j]]+(f"«{h.rt[j+1]-h.rt[j]:.1f}»" if j+1<len(h.rt) and h.rt[j+1]-h.rt[j]>=.6 else "") for j in range(len(h.rt)) if lo<=h.rt[j]<=hi); src="".join("ab?"[h.rs[j]] for j in range(len(h.rt)) if lo<=h.rt[j]<=hi); import itertools
    print(f"{s}:{a} more:"," ".join(f"{QPC[s-1][a-1][w]}[{w}]{t}" for t,w in m),"| from",round(lo,1),r,"|","".join(f"{c}{len(list(g))}" for c,g in itertools.groupby(src)),"cuts",[round(float(c),1) for c in h.cut if lo<=c<=hi])
