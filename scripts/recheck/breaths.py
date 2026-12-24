"""breaths.py rec...: every breath (the voice between two silences) is looked up in the text by its letters; does another place of the text fit clearly better than the words we have there?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import ctypes
_L=ctypes.CDLL("/tmp/rl/c/loc.so"); _u=ctypes.POINTER(ctypes.c_ubyte); _L.globs.restype=ctypes.c_float; _L.path.restype=ctypes.c_float
_p=lambda x:x.ctypes.data_as(_u)
def locate(q,t):
    a=ctypes.c_float(); b,c,h=ctypes.c_int(),ctypes.c_int(),ctypes.c_int(); q=np.ascontiguousarray(q,np.uint8); t=np.ascontiguousarray(t,np.uint8)
    _L.locate(_p(q),len(q),_p(t),len(t),ctypes.byref(a),ctypes.byref(b),ctypes.byref(c),ctypes.byref(h)); return a.value,b.value,c.value,h.value
def globs(q,t): q=np.ascontiguousarray(q,np.uint8); t=np.ascontiguousarray(t,np.uint8); return _L.globs(_p(q),len(q),_p(t),len(t))
def path(q,t):
    q=np.ascontiguousarray(q,np.uint8); t=np.ascontiguousarray(t,np.uint8); at=(ctypes.c_int*len(q))(); s=_L.path(_p(q),len(q),_p(t),len(t),at); return s,list(at)
ND=os.environ.get("ND","/tmp/rl")
def silences(e,ty,minlen=.35):
    """quiet stretches, measured against the loud parts of the 40 s around"""
    ty=min(ty,45); DEP=.6*ty if ty>=26 else .8*ty; n=len(e); step=250; c=np.arange(0,n+step,step); h=np.array([np.percentile(e[max(0,i-1000):i+1000],88) if len(e[max(0,i-1000):i+1000]) else 60 for i in c]); th=np.interp(np.arange(n),c,h)-DEP
    v=e<th; d=np.flatnonzero(np.diff(np.r_[0,v.astype(np.int8),0])); S=[[a,b] for a,b in zip(d[::2],d[1::2])]; M=[]
    for a,b in S:                                     # one or two louder frames inside do not end it
        if M and a-M[-1][1]<=2: M[-1][1]=b
        else: M.append([a,b])
    return [(a*.02,b*.02) for a,b in M if (b-a)*.02>=minlen]
class File:
    """one sound file: its letters, its text word by word, and our word times"""
    def __init__(s_,rec,k,F,N):
        u,d,ay=F[k]; z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); s_.e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); s_.H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; s_.H.append((RED[c][m].astype(np.uint8),t[m]))
        W=[]; TX=[]; own=[]; ev=[]; seen=set(); s_.wi={}
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]; wi0=len(W); s_.wi[(s,a)]=wi0
            for i in range(len(WORDS[s-1][a-1])): W.append((s,a,i)); l=[int(x) for x in letters((s,a,i))]; TX+=l; own+=[len(W)-1]*len(l)
            if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
            J=next((j for j in E.get("jn",[]) if j[0]<=a<=j[1]),None)
            if J and len(J)>2:
                if (s,J[0]) in seen: continue
                seen.add((s,J[0])); ev+=[(t,wi0+n) for t,n in J[2] if n>=0] if a==J[0] else []
            elif E.get("r") and E["r"][a-1]: ev+=[(t,wi0+n) for t,n in E["r"][a-1] if n>=0]
            else: ev+=[(t,wi0+n) for n,t in enumerate(E["w"][a-1])]
        ev.sort(); s_.W=W; s_.TX=np.array(TX,np.uint8); s_.own=np.array(own); s_.ev=ev; s_.et=np.array([t for t,_ in ev]); s_.en=np.array([n for _,n in ev]); s_.LT=[s_.TX[np.searchsorted(s_.own,i):np.searchsorted(s_.own,i+1)] for i in range(len(W))] if len(own) else []
        s_.name=lambda i:f"{W[i][0]}:{W[i][1]}.{W[i][2]+1}"
        s_.inside=sorted((N[str(s)]["segs"][a-1][0],N[str(s)]["segs"][a-1][1]) for s,a in ay if N[str(s)]["segs"][a-1] and not("fs" in N[str(s)] and N[str(s)]["fs"][N[str(s)]["f"][a-1]]["u"]!=u))
    def span(s_,a,b): return s_.TX[np.searchsorted(s_.own,a):np.searchsorted(s_.own,b+1)]
def scan(rec,N=None,F=None):
    N=N or json.load(open(f"{ND}/new_{rec}.json")); F=F or files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]; nb=0
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty); t0=0.; B=[]
        for a,b in S+[(len(X.e)*.02,len(X.e)*.02)]:
            if a-t0>.5: B.append((t0,a))
            t0=b
        for b0,b1 in B:
            i0,i1=np.searchsorted(X.et,b0-.45),np.searchsorted(X.et,b1-.02); mine=[int(x) for x in X.en[i0:i1]]; c0=mine or [int(X.en[max(0,min(len(X.en)-1,i0-1))])]
            To=np.concatenate([X.LT[i] for i in mine]) if mine else np.zeros(0,np.uint8); nb+=1; R=[]; lo,hi=max(0,min(c0)-70),max(c0)+70; p0,p1=np.searchsorted(X.own,lo),np.searchsorted(X.own,hi)
            for h,t in X.H:
                q=h[(t>=b0-.05)&(t<b1+.25)]
                if len(q)<5: continue
                so=globs(q,To); sc,x,y,ht=locate(q,X.TX[p0:p1])
                if y<=x: continue
                R.append((round(sc-so,1),int(X.own[p0+x]),int(X.own[p0+y-1]),round(sc,1),round(so,1),len(q)))
            O.append((k,round(b0,2),round(b1,2),(mine[0],mine[-1]) if mine else None,R,X))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); bad=[]; out=[]
        for k,b0,b1,me,R,X in O:
            g=[r for r in R if r[3]>=.35*r[5]]
            if not g: continue
            best=max(g,key=lambda r:r[3]/r[5]*min(r[5],20)); D=best[0]
            if D<2.5 or any(r[0]<1. for r in g): continue
            inn=any(a-.3<=b0 and b1<=b+.6 for a,b in X.inside) or any(b0<b-.2 and b1>a+.2 for a,b in X.inside)
            (bad if inn else out).append((round(D,1),k,b0,b1,"ours",me and X.name(me[0]),me and X.name(me[1]),"heard",[(X.name(r[1]),X.name(r[2]),round(r[3]/r[5],2),r[5],r[0]) for r in g]))
        json.dump([bad,out],open(f"/tmp/rl/out/br_{rec}.json","w")); print(rec,"breaths",len(O),"another place fits clearly better",len(bad),"by 5 letters",sum(x[0]>=5 for x in bad),"| outside our pieces",len(out),round(sum(x[3]-x[2] for x in out)),"s",flush=True)
