"""checks the new data of a recording: python3 valid.py <rec>... (reads /tmp/rl/new_<rec>.json)"""
import sys;sys.path.insert(0,"/tmp/rl")
from st import *
QN=[[len(w) for w in s] for s in QPC]
def check(rec, N=None, show=6):
    N=N or json.load(open(f"/tmp/rl/new_{rec}.json")); bad=collections.defaultdict(list); D=data(rec); F=files(N); n=0; hot=[]; hoe=[]
    for s,e in N.items():
        if not s.isdigit(): continue
        S=int(s); g=e["segs"]; fs=lambda i:(e["fs"][e["f"][i]] if "fs" in e else e)
        if len(g)!=NAY[S-1] or len(e["w"])!=len(g): bad["length"].append((S,len(g),len(e["w"])))
        inj={}
        for J in e.get("jn",[]):
            a,b=J[0],J[1]
            if not 1<=a<b<=NAY[S-1]: bad["jn range"].append((S,a,b)); continue
            for q in range(a,b+1):
                if q in inj: bad["jn twice"].append((S,q))
                inj[q]=(a,b)
            if any(g[q-1] is None for q in range(a,b+1)): bad["jn with a gap"].append((S,a,b)); continue
            if len({fs(q-1)["u"] for q in range(a,b+1)})!=1: bad["jn over two files"].append((S,a,b))
            for q in range(a,b):
                if abs(g[q-1][1]-g[q][0])>.011: bad["jn borders"].append((S,a,b,g[q-1],g[q]))
            tot=sum(QN[S-1][q-1] for q in range(a,b+1))
            if len(J)>2:
                E=J[2]
                if any(y[0]<x[0] for x,y in zip(E,E[1:])): bad["jn events order"].append((S,a,b))
                if any(not -1<=w<tot for _,w in E) or {w for _,w in E}-{-1}!=set(range(tot)): bad["jn events words"].append((S,a,b))
                if E[0][0]<g[a-1][0]-.01 or E[-1][0]>g[b-1][1]: bad["jn events outside"].append((S,a,b,E[0],E[-1],g[a-1][0],g[b-1][1]))
        prev=None
        for i,x in enumerate(g):
            if x is None: continue
            n+=1; a=i+1; w=e["w"][i]; r=(e.get("r") or [None]*len(g))[i]; f=fs(i); dur=f.get("dur") or 1e9
            if not 0<=x[0]<x[1]<=dur+.6: bad["cut outside the file"].append((S,a,x,dur))
            if x[1]-x[0]<.7: bad["very short"].append((S,a,x))
            if w is None or len(w)!=QN[S-1][i]: bad["number of words"].append((S,a,len(w or []),QN[S-1][i])); continue
            if a not in inj:
                if w[0]<x[0]-.01 or max(w)>x[1]: bad["words outside"].append((S,a,x,w[0],max(w)))
                if any(q<p for p,q in zip(w,w[1:])) and not r: bad["words not rising"].append((S,a))
                if r:
                    if any(q[0]<p[0] for p,q in zip(r,r[1:])): bad["events order"].append((S,a))
                    if {k for _,k in r}-{-1}!=set(range(len(w))): bad["events words"].append((S,a))
                    if r[0][0]<x[0]-.01 or r[-1][0]>x[1]: bad["events outside"].append((S,a))
            if e.get("b"):
                b=e["b"][i]
                if b is None or not 0<=b[0]<b[1]<=(f.get("sz") or 1e12)+1 or not 0<=x[0]-b[2]<.6: bad["bytes"].append((S,a,x,b,f.get("sz")))
            if prev and prev[2]==f["u"] and x[0]<prev[1]-.02: bad["overlap"].append((S,a,prev[1],x[0]))
            prev=(x[0],x[1],f["u"])
    # how loud is it where a piece begins and ends?
    key={u:k for k,(u,_,_) in enumerate(files(D))}
    for u,d,ay in F:
        k=key.get(u); f=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if k is None or not os.path.exists(f): bad["file not heard"].append(ay[0]); continue
        z=np.load(f); dv=z["dv"].astype(float); db=z["db"].astype(float); m=json.loads(str(z["meta"])); lab=set(ay)
        for s,a in ay:
            e=N[str(s)]; g=e["segs"][a-1]; J=next((j for j in e.get("jn",[]) if j[0]<=a<=j[1]),None)
            for which,t in (("start",g[0]),("end",g[1])):
                if J and (which=="start" and a!=J[0] or which=="end" and a!=J[1]): continue
                i=int(t*50)
                if i>=len(dv)-3 or i<=2: continue
                v=dv[i-1:i+2].mean(); p=np.percentile(dv[max(0,i-250):i+250],75)
                (hot if which=="start" else hoe).append((round(p-v,1),s,a))
    q=lambda L:np.percentile([x[0] for x in L],[.5,1,2,5,25,50]).round(1).tolist() if L else []
    print(rec,"ayahs",n,"pieces",sum(len(e.get("jn",[])) for s,e in N.items() if s.isdigit()),"| faults:",{k:len(v) for k,v in bad.items()} or "none"); print("   dB under the voice at a beginning",q(hot),"at an end",q(hoe),"(0.5,1,2,5,25,50 %)")
    for k,v in bad.items(): print("    ",k,v[:show])
    print("     loud beginnings",[x for x in sorted(hot)[:8]]); print("     loud ends",[x for x in sorted(hoe)[:8]])
    return bad
if __name__=="__main__":
    for rec in sys.argv[1:]: check(rec)
