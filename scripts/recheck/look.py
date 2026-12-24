import sys;sys.path.insert(0,"/tmp/rl")
from st import *
from build import load_rule
def name(q): return QPC[q[0]-1][q[1]-1][q[2]] if q[1] else "بسم الله الرحمن الرحيم".split()[q[2]]
C={}
def get(rec,s,a):
    key=(rec,s,a)
    if rec not in C: load_rule(rec); D=data(rec); C[rec]=(D,files(D),{})
    D,F,H=C[rec]
    k=next((k for k,(u,d,ay) in enumerate(F) if (s,a) in ay),None)
    if k is None: k=next(k for k,(u,d,ay) in enumerate(F) if any(q[0]==s for q in ay))
    if k not in H: h=Heard(rec,k,F[k][2]); H[k]=(h,)+tuple(run(h))
    return D,H[k]
def phrases(rec,s,a,b):
    D,(h,O,PH,U)=get(rec,s,a); 
    for A,pq in U or []:
        if any(x[0]==s and a<=x[1]<=b for x in A): print("  unit",A[0],A[-1],pq, "" if pq is None else f"{PH[pq[0]][0].t:.2f}-{PH[pq[1]][-1].te:.2f}")
    for i,p in enumerate(PH):
        if any(h.W[o.w][0]==s and a<=h.W[o.w][1]<=b for o in p): print(f"   phrase {i} {p[0].t:.2f}-{p[-1].te:.2f}:"," ".join(f"{name(h.W[o.w])}[{h.W[o.w][1]}:{h.W[o.w][2]}]"+(f"!{o.good}/{o.n}" if o.good<.6*o.n else "") for o in p))
    lo=min(o.t for o in O if h.W[o.w][0]==s and a<=h.W[o.w][1]<=b)-2; hi=max(o.te for o in O if h.W[o.w][0]==s and a<=h.W[o.w][1]<=b)+2
    for n in "ab":
        t,k,p=h.raw[n]; j=[i for i in range(len(t)) if lo<=t[i]<=hi]; print("   raw",n,"".join(V[k[i]]+(f" «{t[i+1]-t[i]:.1f}» " if i+1<len(t) and t[i+1]-t[i]>=.6 else "") for i in j)[:1200])
    print("   cuts",[round(float(c),1) for c in h.cut if lo<=c<=hi][:60])
    for x in range(a,b+1):
        g=D[str(s)]["segs"][x-1]; r=(D[str(s)].get("r") or [None]*999)[x-1]; print("   old",x,g,"repeats" if r else "")
if __name__=="__main__":
    for x in sys.argv[2:]:
        s,a=x.split(":"); a=[int(v) for v in a.split("-")]; print("==",sys.argv[1],x); phrases(sys.argv[1],int(s),a[0],a[-1])
