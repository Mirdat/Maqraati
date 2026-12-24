"""whole.py rec...: is every last word heard to its end inside its piece, and every first word from its beginning? (by the letters of the two listeners, with their times)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
PAT=os.environ.get("PAT","/tmp/rl/new_%s.json")
def best(h,L):
    """where the letters L are found in h (list of (t, letter)): the matched indices, None for those not heard (edit alignment, the whole of L, any place in h)"""
    n,m=len(L),len(h); C=np.zeros((n+1,m+1)); C[1:,0]=np.arange(1,n+1)*1.0
    for i in range(1,n+1):
        for j in range(1,m+1): C[i,j]=min(C[i-1,j-1]+(0 if L[i-1]==h[j-1][1] else 1.2),C[i-1,j]+1.0,C[i,j-1]+.6)
    j=int(np.argmin(C[n])); c=C[n,j]; i=n; M=[None]*n
    while i>0 and j>0:
        if C[i,j]==C[i-1,j-1]+(0 if L[i-1]==h[j-1][1] else 1.2):
            if L[i-1]==h[j-1][1]: M[i-1]=j-1
            i-=1;j-=1
        elif C[i,j]==C[i-1,j]+1.0: i-=1
        else: j-=1
    return c,M
def check(rec):
    N=json.load(open(PAT%rec)); F=files(data(rec)); ENDS_=[]; BEG=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((t[m],RED[c][m]))
        for s,a in ay:
            E=N[str(s)]
            if E.get("fs") and a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w: continue
            J=next((j for j in E.get("jn",[]) if j[0]<=a<=j[1]),None)
            if not J or J[1]==a:                               # the end of a piece
                wi=len(w)-1
                while wi>0 and not letters((s,a,wi)): wi-=1
                L=[int(c_) for q in range(max(0,wi-1),wi+1) for c_ in letters((s,a,q))]; nl=len(letters((s,a,wi))); r=[]
                for t,c in H:
                    i0=np.searchsorted(t,g[1]-7.0 if len(L)<9 else g[1]-9.0); i1=np.searchsorted(t,g[1]+2.5); h=[(float(x),int(v)) for x,v in zip(t[i0:i1],c[i0:i1])]
                    if not h: r.append(None); continue
                    # the last time this word is said at or before the end
                    co,M=best(h,L); got=[h[i][0] for i in M if i is not None]; lw=[h[i][0] if i is not None else None for i in M[-nl:]]
                    late=[x for x in lw if x is not None and x>g[1]+.12]; bf=[x for x in lw if x is not None and x<=g[1]+.12]
                    if not late or not bf or min(late)-max(bf)>1.3 or late and min(late)<max(bf): late=[]      # (a word that comes again in the next ayah lies there with all its letters)
                    r.append((round(co,1),len(late),len([x for x in lw if x is not None]),nl,round(max(late)-g[1],2) if late else 0,"".join(V[v] for x,v in h if g[1]-1.2<x<=g[1])+"|"+"".join(V[v] for x,v in h if g[1]<x<g[1]+1.2)))
                R=[x for x in r if x and x[0]<=.35*len(L)+.7]
                if R and (min(x[1] for x in R)>=2 or sum(x[1] for x in R)>=3): ENDS_.append((s,a,g[1],[x[1:5] for x in R],R[0][5]))
            if (not J or J[0]==a) and not (a==1) and (s,a) not in MUQ:                   # the beginning
                L=[int(c_) for q in range(min(2,len(w))) for c_ in letters((s,a,q))]; nl=len(letters((s,a,0))); r=[]
                if not nl: continue
                for t,c in H:
                    i0=np.searchsorted(t,g[0]-2.5); i1=np.searchsorted(t,g[0]+(7.0 if len(L)<9 else 9.0)); h=[(float(x),int(v)) for x,v in zip(t[i0:i1],c[i0:i1])]
                    if not h: r.append(None); continue
                    co,M=best(h[::-1],L[::-1]); M=M[::-1]; h_=h[::-1]; fw=[h_[i][0] if i is not None else None for i in M[:nl]]
                    early=[x for x in fw if x is not None and x<g[0]-.02]; r.append((round(co,1),len(early),len([x for x in fw if x is not None]),nl,round(g[0]-min(early),2) if early else 0,"".join(V[v] for x,v in h if g[0]-1.2<x<=g[0])+"|"+"".join(V[v] for x,v in h if g[0]<x<g[0]+1.2)))
                R=[x for x in r if x and x[0]<=.35*len(L)+.7]
                if R and min(x[1] for x in R)>=1: BEG.append((s,a,g[0],[x[1:5] for x in R],R[0][5]))
    return ENDS_,BEG
if __name__=="__main__":
    T=int(os.environ.get("TOP","40"))
    for rec in sys.argv[1:]:
        e,b=check(rec); print(rec,"ends",len(e),"beginnings",len(b),flush=True)
        for x in e[:T]: print("    end",f"{x[0]}:{x[1]}@{x[2]}",x[3],x[4])
        for x in b[:T]: print("    beg",f"{x[0]}:{x[1]}@{x[2]}",x[3],x[4])
