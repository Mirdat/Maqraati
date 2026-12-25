"""sidefix.py rec...: the words on either side of a stop. Where both listeners write one or more words at the beginning (or at the end) of a breath that our word times do not have there:
the word stood on the wrong side of the silence (it is moved), or he said it again after the stop (it is added). WRITE=1 writes, SHOW=n shows."""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
from mend import Rec
from rebreath import times
SH=int(os.environ.get("SHOW","0")); ONLY=os.environ.get("ONLY","")
def run(rec):
    R=Rec(rec); F=R.F; N=R.N; ty=R.ty; st=collections.Counter(); log=[]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty,.4); SE=np.array([y for _,y in S]+[1e9]); seen=set(); TT=lambda ws:np.concatenate([X.LT[w] for w in ws]) if ws else np.zeros(0,np.uint8)
        for s,a in ay:
            if ONLY and f"{s}:{a}" not in ONLY.split(","): continue
            E=N[str(s)]; g=E["segs"][a-1]
            if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
            J=R.group(s,a); p,q=(J[0],J[1]) if J else (a,a)
            if (s,p) in seen: continue
            seen.add((s,p))
            if any((s,x) not in X.wi for x in range(p,q+1)): continue
            t0,t1=E["segs"][p-1][0],E["segs"][q-1][1]; off=X.wi[(s,p)]; n=sum(len(E["w"][x-1]) for x in range(p,q+1)); ev=[[x[0],off+x[1]] for x in R.events(s,p,q) if x[1]>=0 and len(X.LT[off+x[1]])]; rest=[x for x in R.events(s,p,q) if x[1]<0 or not len(X.LT[off+x[1]])]
            if not ev: continue
            i=int(np.searchsorted(SE,t0)); B=[]; c=t0
            while i<len(S) and S[i][0]<t1:
                if S[i][0]-c>.3: B.append((c,min(t1,S[i][0])))
                c=max(c,S[i][1]); i+=1
            if t1-c>.3: B.append((c,t1))
            if len(B)<2: continue
            Q=[[(h[(t>=b0-.05)&(t<b1+.25)],t[(t>=b0-.05)&(t<b1+.25)]) for h,t in X.H] for b0,b1 in B]; info=[]; new=[list(x) for x in ev]
            own=lambda bi:[j for j,x in enumerate(new) if x[0]>=(B[bi][0]-.3 if bi else -1) and x[0]<(B[bi+1][0]-.3 if bi+1<len(B) else 1e9)]
            for bi,(b0,b1) in enumerate(B):
                if any(len(q_)<3 for q_,_ in Q[bi]): continue
                o=own(bi); mine=[new[j][1] for j in o]
                if not mine or max(mine)-min(mine)>250: continue
                base=[globs(q_,TT(mine)) for q_,_ in Q[bi]]
                # more words at the beginning
                if bi:
                    best=None
                    for z in range(1,9):
                        ws=list(range(mine[0]-z,mine[0]))
                        if ws[0]<off: break
                        sc=[globs(q_,TT(ws+mine)) for q_,_ in Q[bi]]
                        if best is None or sum(sc)>best[0]+.5: best=(sum(sc),z,sc)
                    if best:
                        G=[x-y for x,y in zip(best[2],base)]; z=best[1]; gap=b0-B[bi-1][1]; pj=o[0]-1; pt,pw=new[pj] if pj>=0 else (-1,-1)
                        through=pw==mine[0]-1 and gap<.75 and pt>b0-1.8                      # one word with a quiet place inside
                        if min(G)>=1.2 and sum(G)>=3.5 and max(x/len(q_) for x,(q_,_) in zip(best[2],Q[bi]))>.45 and not through:
                            ws=list(range(mine[0]-z,mine[0])); T=times(X,int(np.searchsorted(X.own,ws[0])),int(np.searchsorted(X.own,mine[-1]+1)) if mine==list(range(mine[0],mine[-1]+1)) else int(np.searchsorted(X.own,mine[0]+1)),Q[bi]); r_=new[o[0]][0]; tt=[b0-.02]
                            for w in ws[1:]: tt.append(T.get(w))
                            hi_=tt[0]
                            for y in range(1,len(tt)):                   # not heard: spread
                                if tt[y] is None or tt[y]<=hi_+.05 or tt[y]>=r_-.05: tt[y]=None
                                else: hi_=tt[y]
                            for y in range(1,len(tt)):
                                if tt[y] is None:
                                    y1=next((v for v in range(y+1,len(tt)) if tt[v] is not None),len(tt)); r1=tt[y1] if y1<len(tt) else r_; tt[y]=tt[y-1]+(r1-tt[y-1])/(y1-y+1)
                            if tt[-1]>=r_-.05: st["no room"]+=1; continue
                            moved=False
                            if pw==mine[0]-1 and z==1:
                                pm=[new[j][1] for j in own(bi-1)]
                                if len(pm)>1 and pm[-1]==pw and all(len(q_)>=2 for q_,_ in Q[bi-1]):
                                    d_=[globs(q_,TT(pm[:-1]))-globs(q_,TT(pm)) for q_,_ in Q[bi-1]]; last=max(float(t_[-1]) for _,t_ in Q[bi-1]); hole=B[bi-1][1]-last>1.0
                                    if min(d_)>=0 and sum(d_)>=1. and not hole or pt>B[bi-1][1]-.12: moved=True
                                elif len(pm)==1 and pt>B[bi-1][1]-.12: moved=True
                            if moved: new.pop(pj); new.insert(pj,[r2(tt[0]),ws[0]]); st["moved behind the stop"]+=1
                            else:
                                if z==1 and pw==mine[0]-1: st["said again (same word)"]+=1
                                else: st["words added after the stop"]+=z
                                for v,(t_,w) in enumerate(zip(tt,ws)): new.insert(o[0]+v,[r2(t_),w])
                            info.append((round(b0,2),"moved behind" if moved else "again",[X.name(w) for w in ws],[round(float(x),2) for x in tt],"was at",pt if moved else None,"before the stop",X.name(pw) if pw>=0 else None,[round(x,1) for x in G])); o=own(bi); mine=[new[j][1] for j in o]; base=[globs(q_,TT(mine)) for q_,_ in Q[bi]]
                # more words at the end
                if bi+1<len(B):
                    best=None
                    for z in range(1,9):
                        ws=list(range(mine[-1]+1,mine[-1]+1+z))
                        if ws[-1]>=off+n: break
                        sc=[globs(q_,TT(mine+ws)) for q_,_ in Q[bi]]
                        if best is None or sum(sc)>best[0]+.5: best=(sum(sc),z,sc)
                    if best:
                        G=[x-y for x,y in zip(best[2],base)]; z=best[1]; nj=o[-1]+1; nt,nw=new[nj] if nj<len(new) else (1e9,-1)
                        if min(G)>=1.2 and sum(G)>=3.5 and max(x/len(q_) for x,(q_,_) in zip(best[2],Q[bi]))>.45:
                            ws=list(range(mine[-1]+1,mine[-1]+1+z)); f=int(np.searchsorted(X.own,mine[-1])) if mine!=list(range(mine[0],mine[-1]+1)) else int(np.searchsorted(X.own,mine[0])); T=times(X,f,int(np.searchsorted(X.own,ws[-1]+1)),Q[bi]); l_=new[o[-1]][0]; tt=[T.get(w) for w in ws]; pr=l_
                            for y in range(len(tt)):
                                if tt[y] is not None and (tt[y]<=pr+.05 or tt[y]>=b1-.03): tt[y]=None
                                if tt[y] is not None: pr=tt[y]
                            for y in range(len(tt)):
                                if tt[y] is None:
                                    y1=next((v for v in range(y+1,len(tt)) if tt[v] is not None),len(tt)); r1=tt[y1] if y1<len(tt) else b1; l1=tt[y-1] if y else l_; tt[y]=l1+(r1-l1)/(y1-y+1)
                            if tt[0]<=l_+.05 or tt[-1]>=b1: st["no room"]+=1; continue
                            moved=False
                            if nw==ws[0] and z==1 and B[bi+1][0]-.35<nt<B[bi+1][0]+.35:
                                nm=[new[j][1] for j in own(bi+1)]
                                if len(nm)>1 and nm[0]==nw and all(len(q_)>=2 for q_,_ in Q[bi+1]):
                                    d_=[globs(q_,TT(nm[1:]))-globs(q_,TT(nm)) for q_,_ in Q[bi+1]]; nf=min(float(t_[0]) for _,t_ in Q[bi+1]); hole=nf-B[bi+1][0]>1.0
                                    if min(d_)>=0 and sum(d_)>=1. and not hole: moved=True
                            if moved:
                                new.pop(nj); new.insert(nj,[r2(tt[0]),ws[0]]); st["moved before the stop"]+=1
                                if nj+1<len(new) and new[nj+1][0]-B[bi+1][0]<.8: new[nj+1][0]=r2(B[bi+1][0]-.02)
                            else:
                                st["words added before the stop"]+=z
                                for v,(t_,w) in enumerate(zip(tt,ws)): new.insert(o[-1]+1+v,[r2(t_),w])
                            info.append((round(b1,2),"moved before" if moved else "also before",[X.name(w) for w in ws],[round(float(x),2) for x in tt],"was at",nt if moved else None,"after the stop",X.name(nw) if nw>=0 else None,[round(x,1) for x in G]))
            if not info: continue
            nv=sorted([[t,w-off] for t,w in new]+[list(x) for x in rest],key=lambda x:x[0]); key=f"{s}:{p}-{q}" if q>p else f"{s}:{p}"
            if any(b_[0]<=a_[0]+.01 for a_,b_ in zip(nv,nv[1:])): st["order"]+=1; log.append((key,"REFUSED: order",info[:3])); continue
            if nv[-1][0]>=t1 or nv[0][0]<t0: st["outside"]+=1; log.append((key,"REFUSED: outside",info[:3])); continue
            cnt=[len(E["w"][x-1]) for x in range(p,q+1)]; oo=0; bad=None; W2=[]
            for x in range(p,q+1):
                w=[next((t for t,i in nv if i==oo+z),None) for z in range(cnt[x-p])]
                for z in range(len(w)-1,-1,-1):
                    if w[z] is None: w[z]=r2((w[z+1] if z+1<len(w) else E["segs"][x-1][1])-.02)
                if any(y<=v for v,y in zip(w,w[1:])): bad=w
                if x>p and W2[-1] and w[0]<=W2[-1][0]: bad=w
                W2.append(w); oo+=cnt[x-p]
            if bad: st["first times"]+=1; log.append((key,"REFUSED: order of first times",info[:3])); continue
            st["pieces"]+=1; log.append((key,info))
            for x in range(p,q+1):
                E["w"][x-1]=W2[x-p]
                if x>p: b_=r2(W2[x-p][0]-.02); E["segs"][x-2][1]=b_; E["segs"][x-1][0]=b_
            R.put(s,p,q,nv)
            if q>p: R.bytes(s,*range(p,q+1))
    return R,st,log
if __name__=="__main__":
    for rec in sys.argv[1:]:
        R,st,log=run(rec); json.dump(log,open(f"/tmp/rl/out/sf_{rec}.json","w"),default=str); print(rec,dict(st),flush=True)
        import random; random.seed(3)
        for x in random.sample(log,min(SH,len(log))): print("    ",*x)
        R.save()
