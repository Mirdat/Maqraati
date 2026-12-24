"""a takbir (or tasmi, tahmid) in a piece after the last word or before the first"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import glob,re
recs=sys.argv[1:] or [os.path.basename(p)[4:-5] for p in sorted(glob.glob("/tmp/rl/new_*.json"))]
for r in recs:
    N=json.load(open(f"/tmp/rl/new_{r}.json")); D=data(r); F=files(D); out={}
    for k,(u,d,ay) in enumerate(F):
        f=f"/tmp/rl/lab2/{r}/{k}.npz"
        if not os.path.exists(f): continue
        z=np.load(f); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=[(float(x),V[int(q)]) for x,q in zip(t,z[n+"k"]) if RED[q]]; s="".join(x[1] for x in c)
            for m in re.finditer("(ٱ?لل?ه?[أءٱ]?كبر|[أء]كبر|سمعٱ?لل?هلمن|ربنا?ولك?ٱ?لحمد|ءامين|ٱمين$)",s): H.append((c[m.start()][0],c[m.end()-1][0],m.group(0)))
        for s_,a_ in ay:
            E=N[str(s_)]; g=E["segs"][a_-1]; w=E["w"][a_-1]
            if not g or not w: continue
            txt="".join(V[0:0]) 
            r_=(E.get("r") or [None]*400)[a_-1]; J=next((j for j in E.get("jn",[]) if j[0]<=a_<=j[1]),None)
            if J and a_!=J[1] and a_!=J[0]: continue
            last=max([x for x,i in r_ if i>=0]) if r_ else max(w)
            if J and len(J)>2: last=max(x[0] for x in J[2] if x[1]>=0)
            for a,b,m in H:
                if last+.5<a<g[1]-.2: out.setdefault((s_,a_,round(a/2)),(f"{s_}:{a_}","after the last word",round(last,1),"at",round(a,1),round(b,1),"end",g[1],m))
                elif g[0]-.2<a<b<w[0]-.1: out.setdefault((s_,a_,round(a/2)),(f"{s_}:{a_}","before the first word",round(w[0],1),"at",round(a,1),round(b,1),"begin",g[0],m))
    if out: print(r,len(out),*list(out.values())[:14],sep="\n    ",flush=True)
