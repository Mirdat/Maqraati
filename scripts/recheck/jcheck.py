"""joined borders where it is as quiet as in a stop, and stops where it is hardly quieter at all"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from border import quiet
for rec in sys.argv[1:]:
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); D=data(rec); F=files(D); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); A=[];B=[]; nj=ns=0
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); dv=np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4); S=set(ay)
        for s,a in ay:
            if (s,a+1) not in S: continue
            E=N[str(s)]; g,h=E["segs"][a-1],E["segs"][a]
            if not g or not h or not E["w"][a]: continue
            j=any(q[0]<=a<q[1] for q in E.get("jn",[])); w1=E["w"][a][0]; w0=E["w"][a-1][-1]
            if j: q=quiet(dv,int((w1-.45)*50),int((w1+.12)*50)); nj+=1; A.append((round(float(q[1][0])/min(ty,45),2),f"{s}:{a}",int(q[1][0])))
            elif abs(h[0]-g[1])<.05: q=quiet(dv,int((g[1]-.5)*50),int((h[0]+.6)*50)); ns+=1; B.append((round(float(q[1][0])/min(ty,45),2),f"{s}:{a}",int(q[1][0])))
    A.sort(reverse=True); B.sort()
    print(rec,"typ",ty,"| joined",nj,"as quiet as a stop (>=.75):",sum(x[0]>=.75 for x in A),*[f"{x[1]}({x[2]})" for x in A[:9]],"| stops",ns,"hardly quiet (<.3):",sum(x[0]<.3 for x in B),*[f"{x[1]}({x[2]})" for x in B[:9]],flush=True)
