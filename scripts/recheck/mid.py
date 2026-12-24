"""mid.py rec...: how long is the voice really away between two ayahs? (time under the middle between the voice and the lowest levels of the stops around, and the whole gap under voice-5 dB)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
ND=os.environ.get("ND","/tmp/rl"); PART=float(os.environ.get("PART",".5"))
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]
    FL=json.load(open(f"/tmp/rl/out/floor_{rec}.json")); byk={}
    for x in FL: byk.setdefault(x[12],[]).append(x)
    for k,(u,d,ay) in enumerate(F):
        if k not in byk: continue
        z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same")
        X=sorted(byk[k],key=lambda x:x[5]); st=[x for x in X if not x[11]]
        for x in X:
            d,d1,d2,s,a,g0,lo,gap,sl,hi,med,J,_=x
            nb=sorted([y for y in st if y is not x],key=lambda y:abs(y[5]-g0))[:9]
            if len(nb)<3: continue
            fl=float(np.median([y[6] for y in nb])); fl=min(fl,hi-10); mid=fl+PART*(hi-fl); c=int(g0*50); R=e[max(0,c-14):c+26]
            # the stretch around the lowest place that stays under hi-5
            i=max(0,c-14)+int(np.argmin(R[4:-4]))+4; l=i
            while l>0 and i-l<40 and e[l-1]<hi-5: l-=1
            r=i
            while r+1<len(e) and r-i<40 and e[r+1]<hi-5: r+=1
            q=e[l:r+1]; tm=(q<mid).sum()*.02; O.append((round(float(tm),2),round((r+1-l)*.02,2),s,a,round(g0,2),round(l*.02,2),round((r+1)*.02,2),round(mid,1),round(fl,1),round(hi,1),J))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); O.sort(); json.dump(O,open(f"/tmp/rl/out/mid_{rec}.json","w")); S=np.array([x[0] for x in O if not x[10]] or [9]); J=np.array([x[0] for x in O if x[10]] or [0])
        h=lambda X:[int(((X>=a-1e-6)&(X<b-1e-6)).sum()) for a,b in ((0,.02),(.02,.06),(.06,.1),(.1,.14),(.14,.18),(.18,.22),(.22,.3),(.3,.5),(.5,9))]
        print(rec,"typ",ty,"stops",len(S),h(S),"joined",len(J),h(J),flush=True)
