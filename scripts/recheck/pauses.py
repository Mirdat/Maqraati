"""pauses.py rec...: joined borders (read once) with their longest quiet stretch between the last letter of the ayah before and the first letters of the ayah"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl"); PART=float(os.environ.get("PART",".5"))
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None)
            if not J: continue
            w=E["w"][a-1]; pw=E["w"][a-2]
            if not w or not pw: continue
            n1=len(pw); trans=1; tt=w[0]; tp=pw[-1]
            if len(J)>2:
                off=sum(len(WORDS[s-1][x-1]) for x in range(J[0],a)); ev=J[2]; T=[(ev[i][0],ev[i+1][0]) for i in range(len(ev)-1) if ev[i][1]==off-1 and ev[i+1][1]==off]; trans=len(T)
                if T: tp,tt=T[-1]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,n1-3),n1) for c_ in letters((s,a-1,q))][-6:]
            A=[x for x in (match(h,t,f,tt-1.2,tt+4,True) for h,t in H) if x]; B=[x for x in (match(h,t,l,tt-4,tt+1.0,False) for h,t in H) if x]
            tf=min(x[0]-.12*x[1] for x in A) if A else tt+.5; tl=min(x[0]+.12*x[1] for x in B) if B else tt-.4
            i0=max(0,int((min(tl,tt)-.15)*50)); i1=min(len(e),int(max(tf,tt+.1)*50))
            if i1-i0<5: continue
            hi=np.percentile(e[max(0,i0-250):i1+250],80); th=hi-PART*ty; v=e[i0:i1]<th; best=(0,0,0); j=0
            while j<len(v):
                if v[j]:
                    q=j
                    while q+1<len(v) and (v[q+1] or v[q+2:q+4].any()): q+=1
                    x=((q+1-j)*.02,(i0+j)*.02,(i0+q+1)*.02); best=max(best,x); j=q+1
                else: j+=1
            dep=(hi-e[i0:i1].min())/ty
            O.append((round(best[0],2),round(dep,2),s,a,round(tt,2),round(best[1],2),round(best[2],2),round(tl,2),round(tf,2),trans,len(J)>2))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); O.sort(reverse=True); json.dump(O,open(f"/tmp/rl/out/pauses_{rec}.json","w")); q=np.array([o[0] for o in O] or [0])
        print(rec,"typ",ty,"joined",len(O),"quiet s 50,75,90,95 %",np.percentile(q,[50,75,90,95]).round(2).tolist(),"≥.2:",int((q>=.2).sum()),"≥.3:",int((q>=.3).sum()),"≥.5:",int((q>=.5).sum()),"of these read again there",sum(o[0]>=.3 and o[9]!=1 for o in O),flush=True)
