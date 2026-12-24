"""tanw.py rec...: ayah ends with -an (an alif when he stops: a long vowel; a short vowel and a hum when he reads on): how long is the last vowel?"""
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
            if a==1 or not re.search("ً[اى]?[ۖۗۚۛۜۘۙ۞]*$|ٗ[اى]?[ۖۗۚۛۜۘۙ۞]*$|ًا$|ٗا$",Q_[s-1][a-2].strip()): continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or not -.05<g[0]-pv[1]<.6: continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            if e is None:
                z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
                for n in "ab":
                    t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
            J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None); g0=g[0]
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]
            A=[x for x in (match(h,t,f,g0-1.2,g0+4,True) for h,t in H) if x]; tf=min(x[0]-.12*x[1] for x in A) if A else g0+.3
            i1=int(min(tf+.02,g0+1.2)*50); i0=max(0,int((g0-1.6)*50)); hi=np.percentile(e[max(0,i0-200):i1+200],80)
            # last strong run (>= hi-5) that ends before the first letter's own voice
            v=e[i0:i1]>=hi-5; j=len(v)-1
            if not J: j=min(j,int(g0*50)+1-i0)
            while j>0 and v[j] and J: j-=1                # the voice of the first letter itself
            while j>0 and not v[j]: j-=1            # the hum / the quiet
            b=j
            while b>0 and (v[b-1] or v[max(0,b-3):b-1].all() and b>3): b-=1
            L=(j+1-b)*.02; gap=0; q=j+1
            while q<len(v) and not v[q]: q+=1
            m=e[i0+j+1:i0+q]
            O.append((round(L,2),s,a,round(g0,2),round((q-j-1)*.02,2),round(float(hi-m.min())/ty,2) if len(m) else 0,round(float(hi-np.median(m))/ty,2) if len(m) else 0,1 if J else 0,round((i0+b)*.02,2),round((i0+j+1)*.02,2),round((i0+q)*.02,2)))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); O.sort(); json.dump(O,open(f"/tmp/rl/out/tanw_{rec}.json","w")); S=np.array([x[0] for x in O if not x[7]] or [9]); J=np.array([x[0] for x in O if x[7]] or [0])
        h=lambda X:[int(((X>=a)&(X<b)).sum()) for a,b in ((0,.08),(.08,.12),(.12,.16),(.16,.2),(.2,.25),(.25,.3),(.3,.4),(.4,.6),(.6,9))]
        print(rec,"typ",ty,"stops",len(S),h(S),"joined",len(J),h(J),flush=True)
