"""phrases that no ayah takes: parts of the reading that would be left out"""
import sys;sys.path.insert(0,"/tmp/rl")
from build import *
for rec in sys.argv[1:]:
    D=data(rec);F=files(D);load_rule(rec);L=[];big=0
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz"): continue
        h=Heard(rec,k,ay);O,PH,U=run(h)
        if U is None: L.append(("no way",k)); continue
        used=set()
        for A,pq in U:
            if pq: used|=set(range(pq[0],pq[1]+1))
        for i,p in enumerate(PH):
            if i in used: continue
            n=sum(len(letters(h.W[o.w])) for o in p); a,b=h.W[p[0].w],h.W[p[-1].w]
            L.append((a,b,len(p),round(p[0].t,1),round(p[-1].te,1)))
    c=collections.Counter(min(9,x[2]) if len(x)>2 else 0 for x in L)
    print(rec,"dropped",len(L),"by number of words",sorted(c.items()))
    for x in L:
        if len(x)>2 and x[2]>=3: print("   ",x)
