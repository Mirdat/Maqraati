"""lead2.py rec...: how long is it still at the beginning and at the end of the pieces?"""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
if __name__=="__main__":
    LS,LE=float(os.environ.get("LS","1.0")),float(os.environ.get("LE","1.6"))
    for rec in sys.argv[1:]:
        N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); A=[];B=[];C=[]
        for k,(u,d,ay) in enumerate(F):
            if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
            z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); S=silences(e,ty,.3); SS=np.array([x for x,_ in S]); SE=np.array([x for _,x in S])
            for s,a in ay:
                E=N[str(s)]; g=E["segs"][a-1]
                if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
                J=next((j for j in E.get("jn",[]) if j[0]<=a<=j[1]),None); first=not J or a==J[0]; last=not J or a==J[1]
                if first and len(S):
                    i=int(np.searchsorted(SE,g[0]+.02)); 
                    if i<len(S) and SS[i]<=g[0]+.12: x=SE[i]-g[0]; A.append(x); 
                    else: x=0.
                    if x>LS: C.append(("start",f"{s}:{a}",round(g[0],2),"voice only at",round(float(SE[i]),2),"first word",E["w"][a-1][0]))
                if last and len(S):
                    i=int(np.searchsorted(SS,g[1]-.02))-1
                    if i>=0 and SE[i]>=g[1]-.12: x=g[1]-SS[i]; B.append(x)
                    else: x=0.
                    if x>LE: C.append(("end",f"{s}:{a}",round(g[1],2),"voice until",round(float(SS[i]),2),"next",E["segs"][a] if a<len(E["segs"]) else None))
        A=np.array(A or [0]);B=np.array(B or [0]); print(rec,"still at the beginning: median",round(float(np.median(A)),2),"max",round(float(A.max()),2),"| at the end: median",round(float(np.median(B)),2),"max",round(float(B.max()),2),"| flagged",len(C),flush=True)
        for x in C[:int(os.environ.get("TOP","10"))]: print("     ",*x)
