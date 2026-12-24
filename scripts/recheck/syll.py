"""syll.py rec...: a piece that begins after the first syllable of its ayah (is|tikbaaran, mut|taki'iina, hat|taa; the quiet consonant after it was taken for the stop) begins before that syllable. Prints; WRITE=1 writes."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
_src=open("/tmp/rl/hand.py").read(); _d={"os":os,"np":np,"json":json}; exec(_src[_src.index("def frames_of"):_src.index("def lcs")],_d); frames_of,bytes_of=_d["frames_of"],_d["bytes_of"]
LIM=float(os.environ.get("LIM",".3")); Q_=json.load(open("/home/claude/maqraati/quran.json"))["t"]
NOT={("bandar_haram",39,72),("qarafi",29,66),("sudais",2,220),("minshawi_mjw",2,220),("kurdi",92,16),("juhani",3,64)}
HAND={("bandar",40,37):689.86,("maher",17,7):102.72,("masarawi",58,19):539.92,("mustafa",26,224):1785.74,("minshawi_mjw",37,55):721.5,("burhaji",37,84):428.16,("qarafi",4,23):765.7,("sufi_khalaf",24,1):5.42,("sufi_khalaf",60,1):2.26,("sufi_khalaf",72,1):13.78,("sufi_khalaf",55,10):49.72,("yasser_haram",48,23):363.06,("sudais",75,28):102.14,("tablawi_mjw",38,74):1951.46,("tablawi_mjw",78,25):459.36,("banna_mjw",26,110):2173.94}      # looked at
def first_letter(t,c,f,g,lo=1.0,hi=3.0):
    i0=np.searchsorted(t,g-lo); i1=np.searchsorted(t,g+hi); h=c[i0:i1]; tt=t[i0:i1]
    for i in range(len(h)):
        n_=0
        while n_<len(f) and i+n_<len(h) and h[i+n_]==f[n_]: n_+=1
        if n_>=min(4,len(f)): return float(tt[i])
    return None
def lag_of(rec):
    """how long after the voice begins the listener writes the first letter (the pieces begin .4 s before the voice where there is time for it)"""
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); G=[]
    for k,(u,d,ay) in list(enumerate(F))[::4]:
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p)
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]; w=E["w"][a-1]
            if a==1 or not g or not w or E.get("fs") or any(j[0]<a<=j[1] for j in E.get("jn",[])) or Q_[s-1][a-1].lstrip("۞ ")[0]=="ٱ": continue
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; r=first_letter(t[m],RED[c][m],f,g[0],.3,1.5)
                if r is not None: G.append(r-g[0])
    return float(np.clip(np.median(G)-.4,.05,.22)) if G else .1
if __name__=="__main__":
    for rec in sys.argv[1:]:
        LAG=lag_of(rec)
        P=f"/tmp/rl/new_{rec}.json"; N=json.load(open(P)); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); out=[]
        AT_={}
        def move(E,s,a,ns):
            if not os.environ.get("WRITE"): return
            g=E["segs"][a-1]; w=E["w"][a-1]
            pv=E["segs"][a-2] if a>1 else None; old=g[0]; g[0]=r2(ns)
            if pv and pv[1]>g[0]-.001 and pv[0]<g[0]-.3: pv[1]=g[0]
            J=next((j for j in E.get("jn",[]) if j[0]==a),None); R=J[2] if J and len(J)>2 else (E["r"][a-1] if not J and E.get("r") and E["r"][a-1] else None)
            f0=w[0]
            if w[0]>ns+.3 or w[0]<ns: w[0]=r2(min(ns+.04,(w[1]-.04) if len(w)>1 else ns+.04))
            if R:
                for x in R:
                    if x[1]==0 and abs(x[0]-f0)<.02: x[0]=w[0]; break
            if E.get("b"):
                AT_[k]=AT_.get(k) or frames_of(rec,k,F); at=AT_[k]
                if at:
                    E["b"][a-1]=bytes_of(at,g)
                    if pv: E["b"][a-2]=bytes_of(at,pv)
        for k,(u,d,ay) in enumerate(F):
            p=f"/tmp/rl/lab2/{rec}/{k}.npz"
            if not os.path.exists(p): continue
            z=np.load(p); H=[]; L_=np.maximum(z["dv"].astype(float),z["db"].astype(float)-4); e=np.convolve(L_,np.ones(3)/3,"same"); at=None
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((t[m],RED[c][m]))
            for s,a in ay:
                E=N[str(s)]
                hand=HAND.get((rec,s,a))
                if E.get("fs") or not hand and ((s,a) in MUQ or a==1 and s!=93) or rec=="tablawi_mjw" and not hand or rec=="ranjdar" and (s,a) not in ((2,197),(7,174)): continue
                g=E["segs"][a-1]; w=E["w"][a-1]
                if not g or not w or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
                f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; last=[int(c_) for q in range(len(E["w"][a-2])) for c_ in letters((s,a-1,q))][-8:] if a>1 and E["w"][a-2] else []
                if hand:
                    if hand<g[0]-.02 and g[0]-hand<1.5: out.append((round(hand-g[0],2),f"{s}:{a}",round(g[0],2),"by hand")); move(E,s,a,hand)
                    continue
                T=[first_letter(t,c,f,g[0]) for t,c in H]; v=[x for x in T if x is not None]
                if not v or max(v)-g[0]>=LIM or len(v)==2 and abs(v[0]-v[1])>.16: continue
                if last[-3:]==f[:3] or (len(f)>3 and any(last[i:i+4]==f[:4] for i in range(len(last)))): continue      # the ayah before ends with the same word
                if len(v)==1 and v[0]-g[0]<-.3: continue
                t1=min(v); i1=int((t1-.05)*50); i0=max(int((t1-.5)*50),0)
                # the last letter of the ayah before
                te=max([float(t[np.searchsorted(t,t1-.01)-1]) if np.searchsorted(t,t1-.01)>0 else 0 for t,c in H]); i0=max(i0,int((te-.02)*50))
                if i1-i0<3: i0=i1-3
                gi=int(round(g[0]*50)); lo_=max(int((t1-.46)*50),int((te+.02)*50) if te>t1-.46 else 0)
                if gi-lo_<4: continue
                tb=lo_+int(np.argmax(e[lo_:gi+1])); m0=max(int((te-.02)*50),tb-20); v_=e[m0:tb+1]; m=m0+int(len(v_)-1-np.argmin(v_[::-1])); rise=e[tb]-e[m]; th_=e[m]+.3*rise
                while m<tb and e[m+1]<=th_: m+=1
                m=max(m0,m-2); ns=m*.02; after=e[gi:max(gi+3,int((t1+.12)*50))].min(); pk=e[tb]
                hi=np.percentile(e[max(0,gi-200):gi+200],80); wasl=Q_[s-1][a-1].lstrip("۞ ")[0]=="ٱ"
                if not wasl and t1-g[0]>LAG+.02 : continue
                if wasl and t1-g[0]>.3: continue
                if rise<max(6.0,.3*min(ty,30)) or pk-after<5 or pk<hi-max(16,.6*min(ty,30)): continue      # no syllable of its own before the cut
                out.append((round(ns-g[0],2),f"{s}:{a}",round(g[0],2),round(ns,2),[None if x is None else round(x-g[0],2) for x in T],"last letter",round(te-g[0],2),"rise",int(rise),"at the cut",int(e[int(g[0]*50)])," ".join(str(int(L_[j])) for j in range(max(0,int((g[0]-.5)*50)),int(g[0]*50),2))+" | "+" ".join(str(int(L_[j])) for j in range(int(g[0]*50),min(len(L_),int((g[0]+.3)*50)),2)),"".join(x+" " for x in Q_[s-1][a-1].split()[:2])))
                if g[0]-ns>=.04 and (rec,s,a) not in NOT:
                    move(E,s,a,ns)
        out.sort(key=lambda x:x[0]); sh=[x for x in out if x[0]<=-.04 and (rec,*map(int,x[1].split(":"))) not in NOT]
        print(rec,"typ",ty,"lag",round(LAG,2),"looked at",len(out),"to be moved",len(sh),flush=True)
        for x in sh[:int(os.environ.get("TOP","60"))]: print("    ",*x)
        if os.environ.get("WRITE"): json.dump(N,open(P,"w"),ensure_ascii=False,separators=(",",":"))
