"""vowel.py rec...: borders called a stop where the voice is still strong right before a very short quiet place (a vowel on the last letter: tanaasaruu|na| bal): he reads on"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl"); MAXQ=float(os.environ.get("MAXQ",".2")); TOPD=float(os.environ.get("TOPD","6"))
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]; O0=0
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
            g0=g[0]; f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]
            A=[x for x in (match(h,t,f,g0-1.2,g0+4,True) for h,t in H) if x]; tf=min(x[0]-.12*x[1] for x in A) if A else g0+.5
            i1=min(int(max(tf,g0+.12)*50),len(e)-1); i0=max(0,min(int((g0-.7)*50),i1-40)); hi=np.percentile(e[max(0,i0-250):i1+250],80); th=hi-.45*ty
            # the quiet place at the cut (or the nearest one)
            c=int(g0*50); v=[x for x in range(max(i0,c-12),min(i1,c+16)) if e[x]<th]
            if not v: O0+=1; continue
            j=min(v,key=lambda x:abs(x-c)); q=j
            while j+1<len(e) and (e[j+1]<th or e[j+2:j+4].min(initial=99)<th): j+=1
            while q>i0 and (e[q-1]<th or e[max(i0,q-3):q-1].min(initial=99)<th): q-=1
            ql=(j+1-q)*.02; pk=e[max(i0,q-15):q].max() if q>i0+2 else 0
            if ql<=MAXQ and pk>=hi-TOPD:
                b=max(i0,q-15)+int(np.argmax(e[max(i0,q-15):q])); lowb=e[max(0,b-25):b].min()   # is there a fall before that peak?
                O.append((s,a,g0,round(ql,2),round(hi-pk,1),round(pk-lowb,1),round((hi-e[q:j+1].min())/ty,2),round(q*.02,2),round((j+1)*.02,2)))
    return ty,O,O0
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O,O0=scan(rec); json.dump(O,open(f"/tmp/rl/out/vowel_{rec}.json","w")); print(rec,"typ",ty,"strong right before a short quiet",len(O),"no quiet",O0,"with a fall before",sum(x[5]>=4 for x in O),flush=True)
