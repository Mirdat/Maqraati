"""rebreath.py rec...: the word times breath by breath. The breaths of an ayah (the voice between two silences) are laid on its text together by their letters: read on, or gone back to an earlier word after a stop.
Where our word times say something else, and the letters fit clearly worse, they are put right. WRITE=1 writes, SHOW=n shows."""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
from breaths import _L,_p
from mend import Rec
SH=int(os.environ.get("SHOW","0")); GAIN=float(os.environ.get("GAIN","3.5")); ONLY=os.environ.get("ONLY","")
_f=ctypes.POINTER(ctypes.c_float)
def rows(q,t):
    out=np.zeros(len(t)+1,np.float32); q=np.ascontiguousarray(q,np.uint8); t=np.ascontiguousarray(t,np.uint8); _L.rows(_p(q),len(q),_p(t),len(t),out.ctypes.data_as(_f)); return out
SAKT=("rajih_khallad","sufi_khalaf")
def lay(X,B,wlo,whi,own,p_a,p_b,sakt):
    """the best row of (from, to) for the breaths of a piece; p_a..p_b: the letters of the piece"""
    p0,p1=int(np.searchsorted(X.own,wlo)),int(np.searchsorted(X.own,whi+1)); T=X.TX[p0:p1]; ws=np.unique(np.searchsorted(X.own,np.arange(wlo,whi+2))); wset=set(ws.tolist()); C=[]
    for b,mine in zip(B,own):
        Q=[]
        for h,t in X.H:
            m=(t>=b[0]-.05)&(t<b[1]+.25); Q.append((h[m],t[m]))
        cs,ce=set(),set(); n=max(len(q) for q,_ in Q)
        for q,_ in Q:
            if len(q)<3: continue
            sc,x,y,ht=locate(q,T)
            if y<=x or sc<.2*len(q): continue
            for z in range(-4,5): cs.add(p0+x+z); ce.add(p0+y+z)
            i=int(np.searchsorted(ws,p0+x,"right"))-1; j=int(np.searchsorted(ws,p0+y))
            for z in (-1,0,1): cs.add(int(ws[min(len(ws)-1,max(0,i+z))])); ce.add(int(ws[min(len(ws)-1,max(0,j+z))]))
        if mine: cs.add(int(np.searchsorted(X.own,mine[0]))); ce.add(int(np.searchsorted(X.own,mine[-1]+1)))
        cs=sorted(c for c in cs if p0<=c<p1); ce=sorted(c for c in ce if p0<c<=p1)
        C.append((cs,ce,Q,n))
    # forward
    st=[None]*len(C); prev=None                              # prev: {to: (score, breath, from)}
    back=[]
    for i,(cs,ce,Q,n) in enumerate(C):
        if not cs or not ce or n<3: back.append(None); continue
        good=[q for q,_ in Q if len(q)>=1]; I={}
        gap=B[i][0]-B[i-1][1] if i else 9
        for c in cs:
            if prev is None:
                z=[x for m in own[:i] for x in m]; o_=int(np.searchsorted(X.own,max(z)+1)) if z else p_a
                I[c]=(0. if c==p_a and not z or c==o_ else -.3 if z and p_a<=c<o_ and c in wset else -.5-.7*(c-o_ if c>o_ else c-p_a) if c>p_a else -3.0 if c<p_a else -.5,None)
            else:
                best=(-1e9,None)
                for e,(v,*_) in prev.items():
                    if c==e: t=0. if e in wset or sakt or gap<.45 else -1.0
                    elif c<e: t=-2.0 if c in wset else -4.0
                    else: t=-1.0-.7*(c-e)
                    if v+t>best[0]: best=(v+t,e)
                I[c]=best
        hi=max(ce); nx={}
        for c in cs:
            if I[c][0]<-1e8: continue
            r=sum(rows(q,X.TX[c:hi]) for q in good) if hi>c else None
            if r is None: continue
            for e in ce:
                if e<=c: continue
                v=I[c][0]+float(r[e-c])+(.3 if e in wset else 0)
                if e not in nx or v>nx[e][0]: nx[e]=(v,c,I[c][1])
        if not nx: back.append(None); continue
        back.append(nx); prev=nx
    if prev is None: return None,C
    e=max(prev,key=lambda x:prev[x][0]-(0. if x==p_b else .5+.7*(p_b-x) if x<p_b else 3.0)); out=[None]*len(C)
    for i in range(len(C)-1,-1,-1):
        if back[i] is None: continue
        if e is None: break
        v,c,pe=back[i][e]; out[i]=(c,e); e=pe
    return out,C
def times(X,a,b,Q):
    """when the words of the letters a..b begin: {word: (time, first letter heard?)}"""
    T=X.TX[a:b]; w0=int(X.own[a]); est=[]
    for q,t in Q:
        if len(q)<3: continue
        s,at=path(q,T)
        if s<.25*len(q): continue
        F={}; La={}
        for i,j in enumerate(at):
            if j<0: continue
            w=int(X.own[a+j]); f=int(np.searchsorted(X.own,w))
            if w not in F: F[w]=(float(t[i]),a+j-f)
            La[w]=float(t[i])
        e={}
        for w in F:
            tt,o=F[w]; v=[La[z] for z in range(max(w0,w-2),w) if z in La]; te=v[-1] if v else None; t1=tt-.09*o
            if te is not None: t1=max(t1,te+.04)
            e[w]=(begins(X.W[w],t1,te,X.W[w-1] if w else None) if o==0 else t1-.08,o)
        est.append(e)
    R={}
    for w in set().union(*est) if est else ():
        v=[e[w] for e in est if w in e]; z=[x for x,o in v if o==0] or [x for x,_ in v]; R[w]=sum(z)/len(z) if max(z)-min(z)<.3 else min(z)
    return R
def run(rec):
    R=Rec(rec); F=R.F; N=R.N; ty=R.ty; st=dict(pieces=0,changed=0,ins=0,gone=0,refused=0,gap=0); log=[]; sakt=rec in SAKT
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty,.32); seen=set(); SE=np.array([y for _,y in S]+[1e9])
        for s,a in ay:
            if ONLY and f"{s}:{a}" not in ONLY.split(","): continue
            E=N[str(s)]; g=E["segs"][a-1]
            if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
            J=R.group(s,a); p,q=(J[0],J[1]) if J else (a,a)
            if (s,p) in seen: continue
            seen.add((s,p)); st["pieces"]+=1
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
            if out is None: continue
            # our words breath by breath against the new ones
            new=[]; info=[]; prev=None; ch=False; FW=lambda w:int(np.searchsorted(X.own,w)); SK=lambda w:sakt and len(X.LT[w])>3 and X.LT[w][0]==2 and X.LT[w][1]==26 and X.LT[w][2]==1
            for bi,b in enumerate(B):
                nb=B[bi+1][0] if bi+1<len(B) else 1e9; mine=[x for x in ev if x[0]>=(b[0]-.3 if bi else -1) and x[0]<nb-.3]; keep=[(x[0],x[1],0) for x in mine]
                if out[bi] is None: new+=keep; continue
                a_,e_=out[bi]; w0,w1=int(X.own[a_]),int(X.own[e_-1]); f0=FW(w0); cont=a_>f0 and prev is not None and prev>f0; ws=[w for w in range(w0+(1 if cont else 0),w1+1) if off<=w<off+n]; ow=[off+x[1] for x in mine if x[1]>=0]
                if ow!=ws:
                    To=np.concatenate([X.LT[w] for w in ow]) if ow else np.zeros(0,np.uint8); opts=[To]
                    lw=[(x[0],off+x[1]) for x in ev if x[0]<(b[0]-.3 if bi else -1) and x[1]>=0]; sb=B[bi-1][1] if bi else b[0]; near=lw[-1][1] if lw and lw[-1][0]>=sb-1.3 else None      # our word just before the silence
                    fr=set()
                    if prev is not None: fr.add(int(X.own[max(0,prev-1)]))
                    if lw: fr.add(lw[-1][1])
                    for wp in fr:                              # the end of the word before may be heard in front of ours; the whole of it only if ours stands just before the silence: then it is only a question of the side
                        l_=FW(wp+1) if wp+1<len(X.LT) else len(X.TX); f_=FW(wp)
                        if l_-f_<=14: opts+=[np.concatenate([X.TX[z:l_],To]) for z in range(f_ if wp==near else f_+1,l_)]
                    if ow: L_=X.LT[ow[-1]]; opts+=[o_[:len(o_)-z] for o_ in list(opts) for z in range(1,len(L_)+1) if len(o_)>z]
                    if ow and ow[-1]+1<len(X.LT): opts+=[np.concatenate([o_,X.LT[ow[-1]+1][:z]]) for o_ in opts[:1] for z in range(1,len(X.LT[ow[-1]+1])+1)]
                    G=[]; sn_=0; nq=0
                    for q_,_ in C[bi][2]:
                        if len(q_)<3: continue
                        sn=globs(q_,X.TX[a_:e_]); so=max(globs(q_,o_) for o_ in opts); G.append((sn-so,max(sn,so)/len(q_),len(q_))); sn_+=sn; nq+=len(q_)
                    good=[g_ for g_ in G if g_[1]>=.42] or G; gain=sum(g_[0] for g_ in good)
                    if not good or gain<GAIN*(1 if len(good)>1 else 1.3) or min(g_[0] for g_ in good)<.3 or max(g_[1] for g_ in good)<.5 or sn_<.3*nq: new+=keep; prev=e_; continue
                    # the words that come in must really have been written, by one of them at least
                    inn=list(ws)
                    for w in ow:
                        if w in inn: inn.remove(w)
                    if inn:
                        rt={w:0. for w in inn}
                        for q_,_ in C[bi][2]:
                            if len(q_)<3: continue
                            at=path(q_,X.TX[a_:e_])[1]; hit={j for j in at if j>=0}
                            for w in rt: f_,l_=FW(w),FW(w)+len(X.LT[w]); rt[w]=max(rt[w],sum(1 for j in range(max(f_,a_),min(l_,e_)) if j-a_ in hit)/max(1,min(l_,e_)-max(f_,a_)))
                        if np.mean(list(rt.values()))<.6 or len(X.LT[inn[0]])>3 and rt[inn[0]]<.5: st["weak"]=st.get("weak",0)+1; new+=keep; prev=e_; continue
                    T=times(X,a_,e_,C[bi][2]); on=b[0]+.02; o2=[]
                    if bi and out[bi-1] is None and b[0]-B[bi-1][1]<.5 and B[bi-1][1]-B[bi-1][0]<1.3 and not any(B[bi-1][0]-.3<=x[0]<b[0]-.3 for x in ev): on=B[bi-1][0]+.02      # the first sound of the word stands before a short closure
                    for w in ws:
                        y=min((x for x in mine if off+x[1]==w and x[0]>=b[0]-.12 and (w not in T or abs(x[0]-T[w])<.8)),key=lambda x:abs(x[0]-T.get(w,x[0])),default=None)
                        if w==ws[0] and not cont: tt=y[0] if y and y[0]-on<.35 else on
                        elif y: tt=y[0]
                        else: tt=T.get(w)
                        o2.append([tt,w-off])
                    for z,x in enumerate(o2):
                        if x[0] is None:
                            l=next((o2[v][0] for v in range(z-1,-1,-1) if o2[v][0] is not None),b[0]); r_=[(v,o2[v][0]) for v in range(z+1,len(o2)) if o2[v][0] is not None]; r1=r_[0] if r_ else (len(o2),b[1]); x[0]=l+(r1[1]-l)/(r1[0]-z+1)
                    for z in range(1,len(o2)):
                        if o2[z][0]<=o2[z-1][0]+.03: o2[z][0]=o2[z-1][0]+.04
                    # words of ours that would go, although nothing at all is written there while he is heard: the listeners leave out what is said twice
                    lt=np.sort(np.concatenate([t_ for _,t_ in C[bi][2]])); hole=False; lo_=np.percentile(X.e[max(0,int(b[0]*50)-500):int(b[1]*50)+500],80)-14
                    for t_,i_,_ in keep:
                        if i_<0 or any(w_==i_ and abs(y_-t_)<.8 for y_,w_ in o2): continue
                        z=int(np.searchsorted(lt,t_)); l_=lt[z-1] if z else b[0]; r_=lt[z] if z<len(lt) else b[1]
                        if r_-l_>1.1 and np.mean(X.e[int(l_*50):int(r_*50)+1]>lo_)>.6: hole=True
                    if hole and len(ow)>=len(ws): st["hole"]=st.get("hole",0)+1; new+=keep; prev=e_; continue
                    new+=[(r2(t),w,1) for t,w in o2]+[x for x in keep if x[1]<0]; ch=True; info.append((round(float(b[0]),2),round(float(b[1]),2),"ours",X.name(ow[0]) if ow else None,X.name(ow[-1]) if ow else None,"->",X.name(ws[0]) if ws else "(goes on)",X.name(ws[-1]) if ws else "",[round(g_[0],1) for g_ in G]))
                else: new+=keep
                prev=e_
            new.sort(key=lambda x:(x[0],x[1]))
            # a word on the wrong side of a silence
            for bi in range(1,len(B)):
                if out[bi] is None or out[bi-1] is None or out[bi][0]>out[bi-1][1]+1 or out[bi][0]<out[bi-1][1]-12: continue
                t_s,t_e=B[bi-1][1],B[bi][0]
                for w in sorted({int(X.own[min(len(X.own)-1,out[bi][0])]),int(X.own[max(0,out[bi-1][1]-1)])}):
                    if not off<=w<off+n or SK(w): continue
                    f,l=FW(w),FW(w+1); a1,e2=out[bi-1][0],out[bi][1]
                    if l-f<2 or a1>=f or e2<l: continue
                    V_=[]
                    for (q1,_),(q2,_) in zip(C[bi-1][2],C[bi][2]):
                        if len(q1)<2 or len(q2)<2: continue
                        sc=[globs(q1,X.TX[a1:c])+globs(q2,X.TX[c:e2]) for c in range(f,l+1)]; V_.append((int(np.argmax(sc)),sc))
                    if len(V_)<2: continue
                    J_=[i for i,x in enumerate(new) if x[1]==w-off and t_s-1.5<=x[0]<=t_e+1.5]
                    if len(J_)!=1: continue
                    i=J_[0]; t=new[i][0]
                    if all(v==0 and sc[0]-max(sc[1:])>=.6 for v,sc in V_) and t<t_e-.35:          # said only after it
                        r_=new[i+1][0] if i+1<len(new) else 1e9
                        if t_e+.02<r_-.05: new[i]=(r2(t_e+.02),new[i][1],2)
                    elif all(v==l-f and sc[-1]-max(sc[:-1])>=.6 for v,sc in V_) and t>=t_e-.3:      # said before it
                        T=times(X,a1,out[bi-1][1],C[bi-1][2]).get(w); l0=new[i-1][0] if i else t0
                        if T and l0+.05<T<t_s-.05: new[i]=(r2(T),new[i][1],2)
            for i,(t,w,z_) in enumerate(new):                     # no word begins inside a silence
                j_=int(np.searchsorted(SE,t)); 
                if j_<len(S) and S[j_][0]+.08<t<S[j_][1]-.3 and S[j_][1]<t1 and w>=0 and not SK(off+w):
                    r_=new[i+1][0] if i+1<len(new) else t1
                    if S[j_][1]+.06<r_: new[i]=(r2(S[j_][1]-.02),w,2)
            mv=sum(1 for x in new if x[2]==2)
            if mv: ch=True; st["moved"]=st.get("moved",0)+mv
            if not ch: continue
            new.sort(key=lambda x:(x[0],x[1])); nv=[[r2(t),w] for t,w,_ in new]
            # the same word twice, one after the other: a real repeat only if the breath map says so
            Z=[]
            for x in nv:
                if Z and x[1]==Z[-1][1] and x[1]>=0:
                    b1=next((bi for bi,b in enumerate(B) if Z[-1][0]<b[1]),None); b2=next((bi for bi,b in enumerate(B) if x[0]<b[1]),None); f=int(np.searchsorted(X.own,off+x[1])); l=int(np.searchsorted(X.own,off+x[1]+1))
                    r1=b1 is not None and out[b1] and out[b1][0]<=f and out[b1][1]>=l-1; r2_=b2 is not None and out[b2] and out[b2][0]<=f+1 and out[b2][1]>f
                    if b1==b2 or not (r1 and r2_):
                        if r2_ and not (out[b1] and out[b1][1]>f): Z[-1]=x             # it is said only after the silence
                        continue
                Z.append(x)
            nv=Z; need={i for i in range(n) if len(X.LT[off+i])}; miss=sorted(need-{w for _,w in nv})
            for m in miss:                                    # words that the listeners did not write: at our time, if it fits there
                c_=[x for x in ev if x[1]==m]; done=False
                for x in c_:
                    z=next((i for i,y in enumerate(nv) if y[0]>=x[0]),len(nv)); l=nv[z-1][1] if z else -1; r_=nv[z][1] if z<len(nv) else 10**6
                    if l<m<r_: nv.insert(z,[x[0],m]); done=True; break
                if not done:
                    z=next((i for i,y in enumerate(nv) if y[1]>m and (i==0 or nv[i-1][1]<m)),None)
                    if z is not None:
                        lo_=nv[z-1][0] if z else t0; hi_=nv[z][0]
                        if hi_-lo_>.08: nv.insert(z,[r2(max(lo_+.04,hi_-.3) if hi_-lo_>.4 else (lo_+hi_)/2),m]); done=True
                        elif z+1<len(nv) and nv[z+1][0]-hi_>.12: nv.insert(z,[hi_,m]); nv[z+1][0]=r2(hi_+min(.3,(nv[z+2][0]-hi_)/2 if z+2<len(nv) else .3)); done=True
            miss=sorted(need-{w for _,w in nv}); nm=lambda w:X.name(off+w)
            for z in range(1,len(nv)):
                if nv[z][0]<=nv[z-1][0]+.015: nv[z][0]=r2(nv[z-1][0]+.04)
            key=f"{s}:{p}-{q}" if q>p else f"{s}:{p}"
            if miss: st["refused"]+=1; log.append((key,"REFUSED: words lost",[nm(w) for w in miss][:8],info[:3])); continue
            if nv[-1][0]>=t1 or nv[0][0]<t0: st["refused"]+=1; log.append((key,"REFUSED: outside",nv[0],nv[-1],(t0,t1))); continue
            ins=len([1 for t,w in nv if not any(w==y and abs(t-z)<.3 for z,y in ev)]); de=len([1 for t,w in ev if not any(w==y and abs(t-z)<.3 for z,y in nv)])
            if not ins and not de: continue
            cnt=[len(E["w"][x-1]) for x in range(p,q+1)]; oo=0; bad=None; W2=[]
            for x in range(p,q+1):
                w=[next((t for t,i in nv if i==oo+z),None) for z in range(cnt[x-p])]
                for z in range(len(w)-1,-1,-1):
                    if w[z] is None: w[z]=r2((w[z+1] if z+1<len(w) else E["segs"][x-1][1])-.02)
                if any(y<=v for v,y in zip(w,w[1:])): bad=w
                if x>p and W2[-1] and w[0]<=W2[-1][0]: bad=w
                W2.append(w); oo+=cnt[x-p]
            if bad: st["refused"]+=1; log.append((key,"REFUSED: order of first times",bad[:10],info[:4])); continue
            st["changed"]+=1; st["ins"]+=ins; st["gone"]+=de; log.append((key,"new",ins,"gone",de,info))
            for x in range(p,q+1):
                E["w"][x-1]=W2[x-p]
                if x>p: b_=r2(W2[x-p][0]-.02); E["segs"][x-2][1]=b_; E["segs"][x-1][0]=b_
            R.put(s,p,q,nv)
            if q>p: R.bytes(s,*range(p,q+1))
    return R,st,log
if __name__=="__main__":
    for rec in sys.argv[1:]:
        R,st,log=run(rec); json.dump(log,open(f"/tmp/rl/out/rb_{rec}.json","w"),default=str); print(rec,st,flush=True)
        for x in log[:SH]: print("    ",*x)
        R.save()
