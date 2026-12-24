"""chg.py rec...: where the new cut begins or ends elsewhere than the one that is online"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    A=json.load(open(f"/home/claude/maqraati/data/{rec}.json")); B=json.load(open(f"/tmp/rl/new_{rec}.json")); D=data(rec); F=files(D); S=[];E=[];J=[0,0]; lv={}
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
        for s,a in ay:
            x=A[str(s)]["segs"][a-1]; y=B[str(s)]["segs"][a-1]
            if not x or not y: continue
            f=lambda t:int(e[max(0,min(len(e)-1,int(t*50)))])
            if abs(x[0]-y[0])>.4: S.append((s,a,round(y[0]-x[0],2),f(x[0]),f(y[0])))
            if abs(x[1]-y[1])>.6: E.append((s,a,round(y[1]-x[1],2),f(x[1]),f(y[1])))
    jn=lambda N:{(int(s),g[0],g[1]) for s,e in N.items() if s.isdigit() for g in e.get("jn",[])}
    a,b=jn(A),jn(B); print(rec,"beginnings elsewhere",len(S),"| ends elsewhere",len(E),"| joined before",len(a),"now",len(b),"gone",sorted(a-b)[:6],"new",sorted(b-a)[:6])
    S.sort(key=lambda v:-abs(v[2])); E.sort(key=lambda v:-abs(v[2])); print("    begin (s,a,moved,level before,level now)",S[:14]); print("    end",E[:10])
