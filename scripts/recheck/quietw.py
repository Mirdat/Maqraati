"""quietw.py rec...: no word is lit while he is silent. The words that begin inside a silence go to the breath before it or to the one after it, wherever their letters are, and are timed there. WRITE=1 writes."""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
from mend import Rec
from sync import SOFT
from rebreath import times
def spread(nt,ws,X,lo,hi):
    """fill in the times that are not known (None), by the letters, between lo and hi"""
    for y in range(len(nt)):
        if nt[y] is None:
            y1=next((v for v in range(y+1,len(nt)) if nt[v] is not None),len(nt)); r1=nt[y1] if y1<len(nt) else hi; l1=nt[y-1] if y else lo; nt[y]=l1+(r1-l1)/(y1-y+1)
    return nt
def run(rec):
    R=Rec(rec); F=R.F; N=R.N; st=collections.Counter(); log=[]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,R.ty,.4); A=np.array([a for a,_ in S]+[1e9]); seen=set(); TT=lambda ws:np.concatenate([X.LT[w] for w in ws]) if len(ws) else np.zeros(0,np.uint8); FW=lambda w:int(np.searchsorted(X.own,w))
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]
            if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
            J=R.group(s,a); p,q=(J[0],J[1]) if J else (a,a)
            if (s,p) in seen: continue
            seen.add((s,p))
            if any((s,x) not in X.wi for x in range(p,q+1)): continue
            off=X.wi[(s,p)]; ev=[list(x) for x in R.events(s,p,q)]; ch=False; t0,t1=E["segs"][p-1][0],E["segs"][q-1][1]; i=0
            while i<len(ev):
                t,n=ev[i]; j=int(np.searchsorted(A,t))-1
                if n<0 or not len(X.LT[off+n]) or j<0 or not (S[j][0]+.03<t<S[j][1]-.15): i+=1; continue
                a_,b=S[j]; soft=int(X.LT[off+n][0]) in SOFT
                if b-t<(.4 if soft else .25) or b>t1-.1: i+=1; continue
                z=i
                while z+1<len(ev) and ev[z+1][0]<b-.15 and ev[z+1][1]==ev[z][1]+1: z+=1
                inn=[off+x[1] for x in ev[i:z+1]]; nb=S[j+1][0] if j+1<len(S) else len(X.e)*.02; nb=min(nb,t1); pb=S[j-1][1] if j else 0.; pb=max(pb,t0)
                pre=[off+x[1] for x in ev[:i] if x[0]>=pb-.3 and x[1]>=0]; e_=z
                while e_+1<len(ev) and ev[e_+1][0]<nb-.02 and ev[e_+1][1]>=0: e_+=1
                aft=[off+x[1] for x in ev[z+1:e_+1]]; Q=lambda x,y:[(h[(tt>=x-.05)&(tt<y+.25)],tt[(tt>=x-.05)&(tt<y+.25)]) for h,tt in X.H]; Q0,Q1=Q(pb,a_),Q(b,nb); sc=[]
                for c in range(len(inn)+1): sc.append(sum(globs(q_,TT(pre+inn[:c])) for q_,_ in Q0 if len(q_)>1)+sum(globs(q_,TT(inn[c:]+aft)) for q_,_ in Q1 if len(q_)>1)+(1.5 if c==0 else 0))
                c=int(np.argmax(sc)); lt=max([float(tt[-1]) for _,tt in Q0 if len(tt)] or [pb])
                if c and pre and pre==list(range(pre[0],pre[-1]+1)) and pre[-1]+1==inn[0]:             # said before the stop
                    T=times(X,FW(pre[-1]),FW(inn[c-1]+1),[(q_[tt>=ev[i-1][0]-.1],tt[tt>=ev[i-1][0]-.1]) for q_,tt in Q0]); lo=ev[i-1][0]; nt=[T.get(w) for w in inn[:c]]; hi=lo
                    for y in range(c):
                        if nt[y] is not None and (nt[y]<hi+.08 or nt[y]>a_-.05): nt[y]=None
                        if nt[y] is not None: hi=nt[y]
                    nt=spread(nt,inn[:c],X,lo,a_)
                    if any(y<=x+.05 for x,y in zip([lo]+nt,nt)): st["no room"]+=1; log.append((X.name(off+n),t,"NO ROOM before",round(a_,2))); i=z+1; continue
                    for y in range(c): ev[i+y][0]=r2(nt[y])
                    ch=True; st["before"]+=c; log.append((X.name(off+n),"BEFORE",t,"->",[round(float(x),2) for x in nt],"silence",(round(a_,2),round(b,2)),[round(float(x),1) for x in sc]))
                elif c: c=0
                if c<len(inn):                          # said after it
                    ws=inn[c:]+aft
                    if ws!=list(range(ws[0],ws[0]+len(ws))): ws=ws[:next(v for v in range(1,len(ws)) if ws[v]!=ws[v-1]+1)]
                    m=len(ws); old=[x[0] for x in ev[i+c:i+c+m]]; nt=[b-.02]; T=times(X,FW(ws[0]),FW(ws[-1]+1),Q1)
                    if len(inn)-c==1 and (m==1 or old[1]>b+.3): nt+=old[1:]            # the others are where they were
                    else:
                        nt+=[T.get(w) for w in ws[1:]]; hi=nt[0]
                        for y in range(1,m):
                            if nt[y] is None or nt[y]<hi+.06: nt[y]=old[y] if nt[y] is None and old[y]>max(hi+.06,b+.25) else None
                            if nt[y] is not None: hi=nt[y]
                    end=ev[i+c+m][0] if i+c+m<len(ev) and ev[i+c+m][0]<nb+.5 else nb
                    nt=spread(nt,ws,X,nt[0],end)
                    if any(y<=x+.03 for x,y in zip(nt,nt[1:])) or nt[-1]>=end-.03: st["no room"]+=1; log.append((X.name(off+n),t,"NO ROOM after",round(b,2),[round(float(x),2) for x in nt[:6]]))
                    else:
                        for y,x in enumerate(nt): ev[i+c+y][0]=r2(x)
                        ch=True; st["after" if nt[1:]==old[1:] else "timed anew"]+=1; log.append((X.name(ws[0]),"AFTER" if nt[1:]==old[1:] else "ANEW",[round(x,2) for x in old[:6]],"->",[round(float(x),2) for x in nt[:6]],"silence",(round(a_,2),round(b,2)),[round(float(x),1) for x in sc]))
                i=z+1
            if not ch: continue
            if any(y[0]<=x[0] for x,y in zip(ev,ev[1:])): st["order"]+=1; continue
            cn=[len(E["w"][x-1]) for x in range(p,q+1)]; oo=0; W2=[]
            for x in range(p,q+1):
                w_=[next((t for t,i in ev if i==oo+z),None) for z in range(cn[x-p])]
                for z in range(len(w_)-1,-1,-1):
                    if w_[z] is None: w_[z]=E["w"][x-1][z]
                W2.append(w_); oo+=cn[x-p]
            if any(y<=x for w_ in W2 for x,y in zip(w_,w_[1:])): st["order"]+=1; continue
            for x in range(p,q+1):
                E["w"][x-1]=W2[x-p]
                if x>p and abs(W2[x-p][0]-(E["segs"][x-1][0]+.02))>.03: b_=r2(W2[x-p][0]-.02); E["segs"][x-2][1]=b_; E["segs"][x-1][0]=b_
            R.put(s,p,q,ev)
            if q>p: R.bytes(s,*range(p,q+1))
    return R,st,log
if __name__=="__main__":
    for rec in sys.argv[1:]:
        R,st,log=run(rec); print(rec,dict(st),flush=True)
        for x in log[:int(os.environ.get("SHOW","0"))]: print("    ",*x)
        R.save()
