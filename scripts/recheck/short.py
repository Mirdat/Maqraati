"""short.py rec...: borders called a stop whose quiet (PART of the usual depth under the voice) between the last letter and the first ones lasts MAXQ s or less"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
PART=float(os.environ.get("PART",".45")); MAXQ=float(os.environ.get("MAXQ",".22"))
def scan(rec):
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]; Qs=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or not -.05<g[0]-pv[1]<.6 or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            g0=g[0]; f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-6:]
            A=[x for x in (match(h,t,f,g0-1.2,g0+4,True) for h,t in H) if x]; B=[x for x in (match(h,t,l,g0-4,g0+1.0,False) for h,t in H) if x]
            tf=min(x[0]-.12*x[1] for x in A) if A else g0+.5; tl=min(x[0]+.12*x[1] for x in B) if B else g0-.4
            i0=max(0,int((min(tl-.15,g0-.1,pv[1]))*50)); i1=min(int(max(tf,g0+.12)*50),len(e))
            hi=np.percentile(e[max(0,i0-250):i1+250],80); th=hi-PART*ty; v=e[i0:i1]<th; best=0; j=0
            while j<len(v):
                if v[j]:
                    q=j
                    while q+1<len(v) and (v[q+1] or v[q+2:q+4].any()): q+=1
                    best=max(best,(q+1-j)*.02); j=q+1
                else: j+=1
            Qs.append(best)
            if best<=MAXQ: O.append((round(best,2),s,a,g0,round((hi-e[i0:i1].min())/ty,2)))
    return ty,O,Qs
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O,Q=scan(rec); O.sort(); json.dump(O,open(f"/tmp/rl/out/short_{rec}.json","w")); Q=np.array(Q)
        print(rec,"typ",ty,"n",len(Q),"quiet s .1,1,5,50 %",np.percentile(Q,[.1,1,5,50]).round(2).tolist(),[int(((Q>=a)&(Q<b)).sum()) for a,b in ((0,.05),(.05,.1),(.1,.15),(.15,.2),(.2,.25),(.25,.3),(.3,.35),(.35,.4))],flush=True)
