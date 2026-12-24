"""norm.py rec...: after hand.py: signs without a sound stay inside the piece; ayahs that a damaged recording has lost."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
sys.argv=[sys.argv[0]]+[a for a in sys.argv[1:]]
def frames_of(rec,k,F):
    src=open("/tmp/rl/hand.py").read(); a=src.index("def frames_of"); b=src.index("def lcs"); d={"os":os,"np":np,"json":json}; exec(src[a:b],d); return d["frames_of"](rec,k,F),d["bytes_of"]
for rec in sys.argv[1:]:
    P=f"/tmp/rl/new_{rec}.json"; N=json.load(open(P)); ch=[]
    if rec=="khalid_ghamdi" and N["52"]["segs"][2]:            # "fi raqqin manshur" and the "wa" after it are missing from the file itself
        E=N["52"]; E["segs"][1]=[12.72,14.6]; E["w"][1]=[12.74,13.5]; E["segs"][2]=None; E["w"][2]=None; E["segs"][3][0]=14.6; E["w"][3][0]=14.62
        if E.get("r"): E["r"][1]=[]; E["r"][2]=[]; E["r"][3]=[]
        E["segs"][0][1]=12.72; E["jn"]=[[1,2]]+[[4,7]]+[j for j in E["jn"] if j[0]>7]
        if E.get("b"):
            F=files(data(rec)); k=next(i for i,(u,d,ay) in enumerate(F) if (52,1) in ay); at,by=frames_of(rec,k,F); E["b"][2]=None
            for a in (1,2,4): E["b"][a-1]=by(at,E["segs"][a-1])
        ch.append((52,3,"lost in the file"))
    for s,E in N.items():
        if not s.isdigit(): continue
        S=int(s); inj={a for j in E.get("jn",[]) for a in range(j[0],j[1]+1)}
        for i,g in enumerate(E["segs"]):
            if not g or not E["w"][i] or i+1 in inj: continue
            w=E["w"][i]; lim=r2(g[1]-.04)
            if w[-1]>lim:
                if len(w)>1 and not letters((S,i+1,len(w)-1)): ch.append((S,i+1,"sign",w[-1],"->",lim)); w[-1]=max(lim,w[-2]+.01)
                else: ch.append((S,i+1,"LAST WORD OUTSIDE",w[-2:],g))
            rr=(E.get("r") or [None]*400)[i]
            if rr:
                have={k_ for _,k_ in rr}; miss=[q for q in range(len(w)) if q not in have]
                if miss and all(not letters((S,i+1,q)) for q in miss): rr+=[[w[q],q] for q in miss]; ch.append((S,i+1,"sign added",miss))
                elif miss: ch.append((S,i+1,"WORDS MISSING IN EVENTS",miss))
    if any(E.get("b") for s_,E in N.items() if s_.isdigit()):    # the byte numbers must begin just before the piece
        F=None; AT={}
        for s_,E in N.items():
            if not s_.isdigit() or not E.get("b") or E.get("fs"): continue
            for i,g in enumerate(E["segs"]):
                b=E["b"][i]
                if g and (b is None or not 0<=g[0]-b[2]<.6):
                    F=F or files(data(rec)); k=next((q for q,(u,d,ay) in enumerate(F) if (int(s_),i+1) in ay),None)
                    if k is None: continue
                    if k not in AT: AT[k]=frames_of(rec,k,F)
                    at,by=AT[k]
                    if at: old=b; E["b"][i]=by(at,g); ch.append((int(s_),i+1,"bytes",old,"->",E["b"][i]))
    if ch: print(rec,*ch,sep="\n    ",flush=True)
    if os.environ.get("WRITE"): json.dump(N,open(P,"w"),ensure_ascii=False,separators=(",",":"))
