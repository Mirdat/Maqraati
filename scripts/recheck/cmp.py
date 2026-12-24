"""cmp.py rec...: the new cuts in n2/ against pre/: joins that changed, borders that moved"""
import json,sys,os
T=int(os.environ.get("TOP","14"))
for rec in sys.argv[1:]:
    A=json.load(open(f"/tmp/rl/pre/new_{rec}.json")); B=json.load(open(f"/tmp/rl/n2/new_{rec}.json"))
    J=lambda N:{(int(s),a) for s,e in N.items() if s.isdigit() for j in e.get("jn",[]) for a in range(j[0],j[1])}
    a,b=J(A),J(B); mv=[]; nl=[]
    for s in range(1,115):
        x,y=A.get(str(s)),B.get(str(s))
        if not x or not y: continue
        for i in range(len(x["segs"])):
            g,h=x["segs"][i],y["segs"][i]
            if bool(g)!=bool(h): nl.append((s,i+1,g,h)); continue
            if not g: continue
            if abs(g[0]-h[0])>.12 and (s,i) not in b and i>0: mv.append((round(h[0]-g[0],2),f"{s}:{i+1}",g[0],h[0]))
            if abs(g[1]-h[1])>.12 and (s,i+1) not in b: mv.append((round(h[1]-g[1],2),f"end {s}:{i+1}",g[1],h[1]))
    mv.sort(key=lambda q:-abs(q[0]))
    print(rec,"now joined",len(b-a),[f"{s}:{q}" for s,q in sorted(b-a)][:60],"now apart",len(a-b),[f"{s}:{q}" for s,q in sorted(a-b)][:20],"| nulls",nl[:5],"| moved",len(mv),mv[:T])
