import sys; sys.path.insert(0,"/tmp/rl")
from build import *
for q in sys.argv[1:]:
    rec,x=q.split("/"); s,a=map(int,x.split(":")); load_rule(rec); D=data(rec); F=files(D); k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay); h=Heard(rec,k,F[k][2]); O,P,U=run(h); W=h.W
    f=lambda p:"["+" ".join(f"{W[o.w][1]}.{W[o.w][2]}" for o in P[p])+f" {P[p][0].t:.1f}-{P[p][-1].te:.1f}]"
    print("==",q)
    for A,pq in U:
        if any(z[0]==s and a-2<=z[1]<=a+2 for z in A): print("  unit",[z[1] for z in A],pq," ".join(f(p) for p in range(pq[0],pq[1]+1)) if pq else None)
    ps=[p for p in range(len(P)) if any(W[o.w][0]==s and a-1<=W[o.w][1]<=a+1 for o in P[p])]; print("  phrases"," ".join(f"{p}:{f(p)}" for p in range(max(0,ps[0]-1),min(len(P),ps[-1]+2)))[:900])
