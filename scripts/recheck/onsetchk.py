"""onsetchk.py rec...: beginnings whose first letter was heard before the piece begins, or within its first tenth of a second (a first syllable that is followed by a quiet consonant: is|tikbaaran, mut|taki'iina, hat|taa)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from whole import best
LIM=float(os.environ.get("LIM",".12"))
def scan(rec):
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]; G=[]; KK=set()
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); H=[]; L_=np.maximum(z["dv"].astype(int),z["db"].astype(int)-4)
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((t[m],RED[c][m]))
        for s,a in ay:
            E=N[str(s)]
            if E.get("fs") or (s,a) in MUQ: continue
            g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            if a==1 and w[0]-g[0]>1.0: continue                 # begins with the basmala
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; T=[]
            for t,c in H:
                i0=np.searchsorted(t,g[0]-1.0); i1=np.searchsorted(t,g[0]+3.0); h=c[i0:i1]; tt=t[i0:i1]; r=None
                for i in range(len(h)):
                    n_=0
                    while n_<len(f) and i+n_<len(h) and h[i+n_]==f[n_]: n_+=1
                    if n_>=min(4,len(f)): r=float(tt[i]); break
                T.append(r)
            v=[x for x in T if x is not None]
            if k not in KK: KK.add(k)
            if not v: continue
            G.append(min(v)-g[0])
            if max(v)-g[0]<LIM and len(L_)>g[0]*50+5: out.append((round(min(v)-g[0],2),s,a,g[0],[None if x is None else round(x-g[0],2) for x in T]," ".join(str(int(L_[j])) for j in range(max(0,int((g[0]-.6)*50)),int(g[0]*50),2))+" | "+" ".join(str(int(L_[j])) for j in range(int(g[0]*50),min(len(L_),int((g[0]+.5)*50)),2)),"".join(x+" " for x in Q_[s-1][a-1].split()[:2])))
    return ty,out,G
Q_=json.load(open("/home/claude/maqraati/quran.json"))["t"]
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,o,G=scan(rec); o.sort(key=lambda x:x[0])
        if not G: print(rec,"nothing"); continue
        print(rec,"typ",ty,"first letter after the beginning of the piece (1,5,25,50 %)",np.percentile(G,[1,5,25,50]).round(2).tolist(),"early:",len(o),flush=True)
        for x in o[:int(os.environ.get("TOP","6"))]: print("    ",*x)
