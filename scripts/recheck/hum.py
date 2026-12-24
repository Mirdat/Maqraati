"""hum.py rec...: borders called a stop where the ayah before ends in tanween: short last vowel (after the last consonant) and a flat hum up to the next voice = he reads on"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
import re
ND=os.environ.get("ND","/tmp/rl"); Q_=json.load(open("/home/claude/maqraati/quran.json"))["t"]
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        e=None
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            tx=re.sub("[ۖۗۚۛۜۘۙ۞۩ ]+$","",Q_[s-1][a-2]); kind="an" if re.search("[ًٗ][اى]?$|[اى][ًٗ]$",tx) else "un" if re.search("[ٌٞ]$",tx) else "in" if re.search("[ٍٖ]$",tx) else ""
            if not kind: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or not -.05<g[0]-pv[1]<.6: continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            if e is None:
                z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
                for n in "ab":
                    t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
            J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None); g0=g[0]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))]
            if kind=="an" and len(l)>2 and l[-1]==int(RED[V.index("ا")]): l=l[:-1]           # without the alif: the consonant before it
            l=l[-5:]
            B=[x for x in (match(h,t,l,g0-3,g0+.6,False) for h,t in H) if x]
            if not B: continue
            tl=np.mean([x[0] for x in B])                       # the last consonant heard
            A=[x for x in (match(h,t,f,g0-1.2,g0+4,True) for h,t in H) if x]; tf=min(x[0]-.12*x[1] for x in A) if A else g0+.4
            i0=int((tl-.12)*50); i1=min(int((tf+.04)*50),len(e)-3)
            if i1-i0<8: continue
            hi=np.percentile(e[max(0,i0-200):i1+200],80); pk=e[i0:i0+18].max(); b=i0+int(np.argmax(e[i0:i0+18])); q=b
            while q<i1 and not (e[q]<pk-4.5 and e[q+1]<pk-4.5): q+=1
            fall=q; r=i1
            while r>fall+2 and e[r]>=pk-4.5: r-=1               # back from the voice of the first letter
            m=e[fall:r+1]
            if len(m)<4: O.append((s,a,round(g0,2),kind,round(fall*.02-tl+.12,2),round(len(m)*.02,2),0,0,0,1 if J else 0)); continue
            x=np.arange(len(m)); c=m[2:-2] if len(m)>8 else m; sl=np.polyfit(np.arange(len(c))*.02,c,1)[0] if len(c)>2 else 0
            O.append((s,a,round(g0,2),kind,round(fall*.02-tl+.12,2),round(len(m)*.02,2),round(float(pk-np.median(m)),1),round(float(pk-m.min())/ty,2),round(float(sl),1),1 if J else 0))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); json.dump(O,open(f"/tmp/rl/out/hum_{rec}.json","w"))
        for kd in ("an","un","in"):
            S=[x for x in O if x[3]==kd and not x[9]]; J=[x for x in O if x[3]==kd and x[9]]
            sh=[x for x in S if x[4]<.24 and x[7]<.8]
            print(rec,"typ",ty,kd,"stops",len(S),"vowel 5,25,50 %",np.percentile([x[4] for x in S] or [0],[5,25,50]).round(2).tolist(),"joined",len(J),"vowel 50,75,95 %",np.percentile([x[4] for x in J] or [0],[50,75,95]).round(2).tolist(),"doubtful",len(sh),flush=True)
