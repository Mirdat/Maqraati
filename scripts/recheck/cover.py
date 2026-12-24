"""cover.py rec...: ayahs whose first or last words (or some in the middle) are not heard in their piece at all"""
import sys;sys.path.insert(0,"/tmp/rl")
from rebreath import *
def scan(rec):
    R=Rec(rec); F=R.F; N=R.N; ty=R.ty; O=[]; sakt=rec in SAKT
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty,.32); seen=set(); SE=np.array([y for _,y in S]+[1e9])
        for s,a in ay:
            E=N[str(s)]; g=E["segs"][a-1]
            if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
            J=R.group(s,a); p,q=(J[0],J[1]) if J else (a,a)
            if (s,p) in seen: continue
            seen.add((s,p))
            if any((s,x) not in X.wi for x in range(p,q+1)): continue
            t0,t1=E["segs"][p-1][0],E["segs"][q-1][1]; off=X.wi[(s,p)]; n=sum(len(E["w"][x-1]) for x in range(p,q+1)); ev=[list(x) for x in R.events(s,p,q)]
            if not n or not sum(len(X.LT[off+i]) for i in range(n)): continue
            i=int(np.searchsorted(SE,t0)); B=[]; c=t0
            while i<len(S) and S[i][0]<t1:
                if S[i][0]-c>.12: B.append((c,min(t1,S[i][0])))
                c=max(c,S[i][1]); i+=1
            if t1-c>.12: B.append((c,t1))
            if not B or len(B)>300: continue
            own=[[off+x[1] for x in ev if x[1]>=0 and x[0]>=(b[0]-.3 if bi else -1) and x[0]<(B[bi+1][0]-.3 if bi+1<len(B) else 1e9)] for bi,b in enumerate(B)]
            pa,pb=int(np.searchsorted(X.own,off)),int(np.searchsorted(X.own,off+n)); out,C=lay(X,B,max(0,off-2),min(len(X.W)-1,off+n+1),own,pa,pb,sakt)
            if out is None: O.append((s,p,q,"nothing heard",round(t0,1),round(t1,1))); continue
            # which letters are matched by either listener
            hit=np.zeros(pb-pa,bool)
            for o_,(_,_,Q,_) in zip(out,C):
                if not o_: continue
                for q_,_ in Q:
                    if len(q_)<3: continue
                    for j in path(q_,X.TX[o_[0]:o_[1]])[1]:
                        if j>=0 and pa<=o_[0]+j<pb: hit[o_[0]+j-pa]=True
            fr=np.array([hit[int(np.searchsorted(X.own,off+i))-pa:int(np.searchsorted(X.own,off+i+1))-pa].mean() if len(X.LT[off+i]) else 1. for i in range(n)])
            w=0
            while w<n and fr[w]<.34: w+=1
            v=0
            while v<n and fr[n-1-v]<.34: v+=1
            Lw=sum(len(X.LT[off+i]) for i in range(w)); Lv=sum(len(X.LT[off+n-1-i]) for i in range(v)); mid=0; run=0; at=0
            for i in range(w,n-v):
                run=run+len(X.LT[off+i]) if fr[i]<.34 else 0
                if run>mid: mid=run; at=i
            O.append((s,p,q,w,Lw,v,Lv,mid,X.name(off+at),round(t0,2),round(t1,2),round(float(fr.mean()),2),n,k))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); json.dump(O,open(f"/tmp/rl/out/cv_{rec}.json","w")); no=[x for x in O if x[3]=="nothing heard"]; A=[x for x in O if x[3]!="nothing heard"]
        st=[x for x in A if x[4]>=5]; en=[x for x in A if x[6]>=5]; md=[x for x in A if x[7]>=9]
        print(rec,"pieces",len(O),"nothing heard",len(no),"| beginning not heard (5 letters)",len(st),[(f"{x[0]}:{x[1]}",x[3]) for x in sorted(st,key=lambda x:-x[4])[:6]],"| end",len(en),[(f"{x[0]}:{x[2]}",x[5]) for x in sorted(en,key=lambda x:-x[6])[:6]],"| middle (9)",len(md),[(x[8],x[7]) for x in sorted(md,key=lambda x:-x[7])[:5]],flush=True)
