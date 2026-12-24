import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def nm(s,a,i): return QPC[s-1][a-1][i] if i>=0 else "…"
def view(rec,items):
    only=sorted({s for s,_,_ in items}); D,N,I=make(rec,only); HH,F=I["HH"],I["F"]
    for s,a,b in items:
        for x in range(a,b+1):
            for tag,e in (("old",D[str(s)]),("new",N[str(s)])):
                g=e["segs"][x-1]; print(f"{tag} {s}:{x} {g}"," ".join(f"{nm(s,x,i)}{t:.1f}" for t,i in evs(e,x)) if g else "")
            jn=[g for g in N[str(s)].get("jn",[]) if g[0]<=x<=g[1]]
            if jn: print("    joined",jn[0][:2], "back:" if len(jn[0])>2 else "", " ".join(f"{i}@{t}" for t,i in jn[0][2]) if len(jn[0])>2 else "")
        for k in HH:
            if any(q[0]==s and a<=q[1]<=b for q in F[k][2]):
                h=HH[k][0]; e=N[str(s)]; lo=min(D[str(s)]["segs"][a-1][0] if D[str(s)]["segs"][a-1] else 9e9,e["segs"][a-1][0])-1; hi=max(D[str(s)]["segs"][b-1][1] if D[str(s)]["segs"][b-1] else 0,e["segs"][b-1][1])+1
                for n in "ab":
                    t,kk,p=h.raw[n]; j=[i for i in range(len(t)) if lo<=t[i]<=hi]; print("   raw",n,"".join((V[kk[i]] if kk[i]<63 else "#")+(f" «{t[i]:.1f}|{t[i+1]-t[i]:.1f}» " if i+1<len(t) and t[i+1]-t[i]>=.7 else "") for i in j)[:1500])
                print("   cuts",[round(float(c),1) for c in h.cut if lo<=c<=hi][:80]); break
        print()
if __name__=="__main__":
    it=[]
    for x in sys.argv[2:]: s,a=x.split(":"); a=[int(v) for v in a.split("-")]; it.append((int(s),a[0],a[-1]))
    view(sys.argv[1],it)
