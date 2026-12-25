"""sync.py rec...: the beginning of every word against its letters. Where both listeners hear the first letter of a word clearly later (or earlier) than the time we give for it, the time is put right:
the highlight must not run ahead while the word before is still held (a long madd, a pause), nor come after the voice. WRITE=1 writes, SHOW=n shows."""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
from mend import Rec,TB
SOFT={6,15,18,19,13,29,14,7,22,17,16,5}      # t, th, h, kh, s, sh, s, t, f, q, k, h: closed or soft at the beginning
SH=int(os.environ.get("SHOW","0")); EARLY=float(os.environ.get("EARLY",".4")); LATE=float(os.environ.get("LATE",".3")); ONLY=os.environ.get("ONLY","")
TW="\u064b\u064c\u064d\u065e\u0656\u0657\u08f0\u08f1\u08f2"
def last_of(q):
    """how a word ends in the text: "tan" tanween, "n" / "m" without a vowel, or """""
    s,a,i=q; w=[v for v in ST._U[s-1][a-1].split() if any(map(ST._B,v))]
    if i>=len(w): return ""
    L=[]
    for c in w[i]:
        if ST._B(c): L.append([c,""])
        elif L: L[-1][1]+=c
    if any(c in TW for l in L[-2:] for c in l[1]): return "tan"
    c,m=L[-1]
    return {"ن":"n","م":"m"}.get(c,"") if not any(x in "\u064e\u064f\u0650\u0651" for x in m) else ""
LEFT=[]
def heard(X,seg,H,t0,t1):
    """for the events seg [(t, w)]: (first letter, its number in the word, last letter of the word, how much of the word was heard), for one listener"""
    h,t=H; m=(t>=t0-.1)&(t<t1+.25); q=h[m]; tt=t[m]; T=np.concatenate([X.LT[w] for _,w in seg]) if seg else np.zeros(0,np.uint8)
    if len(q)<3 or not len(T): return {}
    own=np.concatenate([np.full(len(X.LT[w]),z) for z,(_,w) in enumerate(seg)]); off=np.concatenate([np.arange(len(X.LT[w])) for _,w in seg]); s,at=path(q,T); R={}
    for i,p in enumerate(at):
        if p<0: continue
        z=int(own[p]); o=int(off[p])
        if z not in R: R[z]=[float(tt[i]),o,float(tt[i]),1,o]
        else: R[z][2]=float(tt[i]); R[z][3]+=1; R[z][4]=o
    ex=[(float(tt[i]),int(q[i])) for i,p in enumerate(at) if p<0]              # letters that found no place
    return {z:(f,o,l,c/len(X.LT[seg[z][1]]),lo,ex) for z,(f,o,l,c,lo) in R.items()}
def run(rec):
    R=Rec(rec); F=R.F; N=R.N; ty=R.ty; st=collections.Counter(); log=[]; D=[]; byhand={x for t in ("join","last","cut","far","names","events") for x in TB.get(t,{}).get(rec,{})}
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty,.2); SE=np.array([y for _,y in S]+[1e9]); seen=set()
        for s,a in ay:
            if ONLY and f"{s}:{a}" not in ONLY.split(","): continue
            E=N[str(s)]; g=E["segs"][a-1]
            if not g or "fs" in E and E["fs"][E["f"][a-1]]["u"]!=u: continue
            J=R.group(s,a); p,q=(J[0],J[1]) if J else (a,a)
            if (s,p) in seen: continue
            seen.add((s,p))
            if any((s,x) not in X.wi for x in range(p,q+1)): continue
            t0,t1=E["segs"][p-1][0],E["segs"][q-1][1]; off=X.wi[(s,p)]; ev=[list(x) for x in R.events(s,p,q)]; ix=[i for i,x in enumerate(ev) if x[1]>=0 and len(X.LT[off+x[1]])]; seg=[(ev[i][0],off+ev[i][1]) for i in ix]; st["words"]+=len(seg)
            if len(seg)<2: continue
            # pieces of about 80 words, cut where the text is read on
            parts=[]; i=0
            while i<len(seg):
                j=min(len(seg),i+80)
                while j<len(seg) and seg[j][1]!=seg[j-1][1]+1: j+=1
                if len(seg)-j<8: j=len(seg)
                parts.append((i,j)); i=j
            HR=[{},{}]
            for i,j in parts:
                i0=max(0,i-3); j0=min(len(seg),j+3); a0=seg[i0][0]-.1 if i0 else t0; b0=seg[j0][0]+.3 if j0<len(seg) else t1
                for n in (0,1):
                    r_=heard(X,seg[i0:j0],X.H[n],a0,b0)
                    for z,v in r_.items():
                        if i<=z+i0<j: HR[n][z+i0]=v
            cnt=collections.Counter(w for _,w in seg); new={}; M=set()
            for z in range(1,len(seg)):
                t,w=seg[z]; pt,pw=seg[z-1]
                if pw!=w-1: continue
                if X.W[w][2]==0 and f"{X.W[w][0]}:{X.W[w][1]}" in byhand: continue
                if any(v==w and abs(tt-t)<40 for x,(tt,v) in enumerate(seg) if x!=z) or any(v==pw and abs(tt-pt)<40 for x,(tt,v) in enumerate(seg) if x!=z-1): st["said twice"]+=1; continue
                q_=X.W[w]; kd=kind(q_); nl=len(X.LT[pw]); L_=len(X.LT[w]); e_=last_of(X.W[pw]); g1=int(X.LT[w][0]); own2={int(c) for c in X.LT[w][:2]}; est=[]; tes=[]; fs=[]; how=""
                for n in (0,1):
                    x,v=HR[n].get(z),HR[n].get(z-1); te=v[2] if v and v[3]>=.4 and v[4]>=nl-3 else None
                    if te is not None: tes.append(te)
                    if not x or x[1]>2 or x[1]>=L_ or x[3]<.4 or x[1] and kd=="inn": continue
                    f,o=x[0],x[1]; ex=[y_ for y_,c in x[5] if c in own2 and (te if te is not None else pt)+.05<y_<f-.12]
                    if ex and f-min(ex)<2.5: f=min(ex); o=0; how="t"
                    y_=(begins(q_,f,te,X.W[pw]) if te is not None else f-(LAG[kd][1] or .3)) if o==0 else f-.12*o-.06
                    if te is not None: y_=max(y_,te+.03)
                    est.append((y_,f,te,x[3]*(v[3] if v else .3),o)); fs.append(f)
                if not est and len(tes)<2: continue
                sil=None; y=None
                if len(tes)==2 and abs(tes[0]-tes[1])>.5: continue
                te=max(tes) if tes else None
                if len(est)==2 and abs(est[0][0]-est[1][0])<.35: y=(est[0][0]+est[1][0])/2; how+="2" if est[0][4]==est[1][4]==0 and min(e[3] for e in est)>=.36 else "2~"
                elif len(est)==2:
                    c=[e for e in est if e[4]==0 and e[3]>=.5]
                    if len(c)==1 and c[0][0]<=min(e[0] for e in est)+.01: y=c[0][0]; how+="1of2"
                elif len(est)==1 and est[0][3]>=.6 and est[0][4]==0 and est[0][2] is not None: y=est[0][0]; how+="1"
                if te is not None and fs:
                    for x0,x1 in S[max(0,int(np.searchsorted(SE,min(t,min(tes))-.1))):]:
                        if x0>max(fs): break
                        if x0>te-.12 and x1<min(fs)+.12: sil=(x0,x1)
                soft=g1 in SOFT or kd in ("as","at")
                if sil and sil[1]-sil[0]<(.5 if soft else .3): sil=None
                if sil: y=sil[1]-.02; how="|"
                if y is None:
                    if len(tes)==2 and t<min(tes)-.12 and not fs: y=min(tes)+.1; how="after"          # not heard itself, but the word before is still being said
                    else: continue
                st["measured"]+=1; d_=y-t; D.append(d_)
                if how in ("2","t2","2~") and abs(d_)<.35: M.add(z)
                if not sil and (e_ in ("tan","n") and g1 in (3,4,24,25) or e_=="m" and g1==24):       # the held sound is the first letter of this word: it begins with it
                    if te is None: continue
                    y=min(tes)+.12; d_=y-t
                    if d_<.3: continue
                need=dict(zip(("2","t2","2~","t2~","1of2","t1of2","1","t1","|","after"),(EARLY,EARLY,.5,.5,.6,.6,.7,.7,.25,.2)))[how]
                if d_>0: ok_=d_>=need and (not fs or y<max(fs))
                else: ok_=how=="2" and (t-max(fs)>=.12 and d_<=-.2 or d_<=-.5 and kd in ("","a","al","sh"))
                if not ok_: continue
                new[z]=(r2(y),round(d_,2),how,[round(v,2) for v in tes],[round(v,2) for v in fs])
            for z in range(len(seg)-2,0,-1):                       # not heard itself, but the word after it was found beyond a pause, and there is more voice after the pause than that word needs: it was said after the pause too
                if z in new and new[z][2]!="after" or any(HR[n].get(z) and HR[n][z][3]>=.4 for n in (0,1)) or z+1 not in new or new[z+1][1]<.8 or seg[z][1]!=seg[z-1][1]+1 or seg[z+1][1]!=seg[z][1]+1: continue
                t,w=seg[z]; P=[HR[n][z-1][2] for n in (0,1) if HR[n].get(z-1) and HR[n][z-1][3]>=.4]
                c=[x for x in S if x[1]-x[0]>=.5 and x[0]>t-.1 and x[1]<new[z+1][0]-.35 and all(p_<x[0]+.12 for p_ in P)]
                if c and P: new[z]=(r2(c[-1][1]-.02),round(c[-1][1]-.02-t,2),"pulled",[round(v,2) for v in P],[])
            if not new: continue
            T=[t for t,_ in seg]; ok=dict(new); rank={"2":0,"|":1,"pulled":2,"2~":3,"t2":4,"t2~":5,"1of2":6,"1":7,"t1":8,"t1of2":8,"after":9}
            for _ in range(30):                                # the order must stay: words that were not heard give way, of two that contradict each other the surer one stays
                Y=[ok[z][0] if z in ok else T[z] for z in range(len(T))]; bad=[z for z in range(1,len(Y)) if Y[z]<Y[z-1]+.05 and (z in ok or z-1 in ok)]
                if not bad: break
                z=bad[0]; sure=lambda x:0<=x<len(T) and (x in ok and ok[x][2]!="spread" or x in M or x==0)
                l=z-1; r=z
                while l>0 and not sure(l) and not (l not in ok and T[l]<=Y[z]-.3*(z-l)): l-=1
                while r<len(T) and not sure(r) and not (r not in ok and T[r]>=Y[l]+.3*(r-l)): r+=1
                hi=(ok[r][0] if r in ok else T[r]) if r<len(T) else t1-.1; lo=ok[l][0] if l in ok else T[l]
                if r-l>1 and hi-lo>.09*(r-l) and all(seg[x+1][1]==seg[x][1]+1 for x in range(l,min(r,len(T)-1))):       # spread the ones between the two that are sure, by their letters
                    n_=[max(1,len(X.LT[seg[x][1]])) for x in range(l,r)]; tt=sum(n_); c=0
                    for x in range(l+1,r): c+=n_[x-l-1]; v_=lo+(hi-lo)*c/tt; ok[x]=(r2(v_),round(v_-T[x],2),"spread",[],[])
                    continue
                c=[x for x in (l,r) if x in ok and ok[x][2]!="spread"]
                if not c: break
                x=max(c,key=lambda x:(rank.get(ok[x][2],9),abs(ok[x][1]))); ok.pop(x)
                for x in [x for x in ok if ok[x][2]=="spread"]: ok.pop(x)
                if x in M: M.discard(x)
            Y=[ok[z][0] if z in ok else T[z] for z in range(len(T))]
            if any(b_<a_+.04 and (i in ok or i+1 in ok) for i,(a_,b_) in enumerate(zip(Y,Y[1:]))): st["order"]+=1; LEFT.append((rec,[("ORDER",f"{s}:{p}-{q}")])); continue
            st["left out"]+=len(new)-len(ok); left=[(X.name(seg[z][1]),T[z],"->")+tuple(new[z])+("before",T[z-1],"after",T[z+1] if z+1<len(T) else None) for z in new if z not in ok]
            if left: LEFT.append((rec,left))
            for z in ok: ev[ix[z]][0]=ok[z][0]; st["early" if ok[z][1]>0 else "late"]+=1; st["how "+ok[z][2]]+=1; log.append((X.name(seg[z][1]),T[z],"->",*ok[z],kind(X.W[seg[z][1]])))
            if not ok: continue
            if any(y[0]<=x[0] for x,y in zip(ev,ev[1:])):
                for i in range(1,len(ev)):
                    if ev[i][1]<0 and ev[i][0]<=ev[i-1][0]: ev[i][0]=r2(ev[i-1][0]+.02)
            cn=[len(E["w"][x-1]) for x in range(p,q+1)]; oo=0; W2=[]
            for x in range(p,q+1):
                w_=[next((t for t,i in ev if i==oo+z),None) for z in range(cn[x-p])]
                for z in range(len(w_)-1,-1,-1):
                    if w_[z] is None: w_[z]=r2((w_[z+1] if z+1<len(w_) else E["segs"][x-1][1])-.02)
                W2.append(w_); oo+=cn[x-p]
            if any(y<=x for w_ in W2 for x,y in zip(w_,w_[1:])) or any(y[0]<=x[-1] and not (J and len(J)>2) for x,y in zip(W2,W2[1:])): st["first times"]+=1; log.append((f"{s}:{p}-{q}","REFUSED")); continue
            st["pieces changed"]+=1
            for x in range(p,q+1):
                E["w"][x-1]=W2[x-p]
                if x>p and abs(W2[x-p][0]-(E["segs"][x-1][0]+.02))>.03: b_=r2(W2[x-p][0]-.02); E["segs"][x-2][1]=b_; E["segs"][x-1][0]=b_
            R.put(s,p,q,ev)
            if q>p: R.bytes(s,*range(p,q+1))
    return R,st,log,np.array(D or [0])
def squeeze(R,st):
    """a word of two letters or more is lit for at least .12 s, where its neighbours have time to spare"""
    for s in range(1,115):
        E=R.N.get(str(s))
        if not E: continue
        done=set()
        for a in range(1,NAY[s-1]+1):
            if not E["segs"][a-1]: continue
            J=R.group(s,a); p,q=(J[0],J[1]) if J else (a,a)
            if p in done: continue
            done.add(p); ev=[list(x) for x in R.events(s,p,q)]; cn=[len(E["w"][x-1]) for x in range(p,q+1)]; nm=[(x,i) for x in range(p,q+1) for i in range(cn[x-p])]; end=E["segs"][q-1][1]; ch=0
            for i in range(len(ev)-1):
                d=ev[i+1][0]-ev[i][0]
                if d>=.115 or ev[i][1]<0 or ev[i+1][1]!=ev[i][1]+1 or len(letters((s,)+nm[ev[i][1]]))<2: continue
                need=.12-d; g1=(ev[i+2][0] if i+2<len(ev) else end)-ev[i+1][0]; g0=ev[i][0]-ev[i-1][0] if i else 0
                if g0>.4 and i and nm[ev[i][1]][1]: x=min(need,.06) if g1>.4 else need; ev[i][0]=r2(ev[i][0]-x); need-=x; ch+=1
                if need>.005 and g1>.4 and nm[ev[i+1][1]][1]: ev[i+1][0]=r2(ev[i+1][0]+need); ch+=1
            if not ch: continue
            oo=0; W2=[]
            for x in range(p,q+1):
                w_=[next((t for t,i in ev if i==oo+z),None) for z in range(cn[x-p])]
                for z in range(len(w_)-1,-1,-1):
                    if w_[z] is None: w_[z]=E["w"][x-1][z]
                W2.append(w_); oo+=cn[x-p]
            if any(y<=x for w_ in W2 for x,y in zip(w_,w_[1:])): continue
            for x in range(p,q+1): E["w"][x-1]=W2[x-p]
            R.put(s,p,q,ev); st["squeezed"]+=ch
if __name__=="__main__":
    for rec in sys.argv[1:]:
        R,st,log,D=run(rec); squeeze(R,st); json.dump(log,open(f"/tmp/rl/out/sy_{rec}.json","w"),default=str); print(rec,dict(st),"median",round(float(np.median(D)),2),flush=True)
        import random; random.seed(1)
        for x in random.sample(log,min(SH,len(log))): print("    ",*x)
        R.save()
    if os.environ.get('LEFT'):
        for r_,l_ in LEFT:
            for x in l_: print('LEFT',r_,*x)
