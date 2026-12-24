"""hand.py rec...: last corrections of the openings of the surahs in new_<rec>.json (what lies before the last stop before the first word goes; a few by hand). Prints what it changes; WRITE=1 writes."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def frames_of(rec,k,F):
    ff=f"/tmp/rl/lab2/{rec}/frames{k}.npz"
    if os.path.exists(ff): z=np.load(ff); return z["t"].astype(float),z["pos"].astype(np.int64),int(z["sz"])
    z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); m=json.loads(str(z["meta"])); dl=z["dl"].astype(np.int64)
    if m["nf"]<=20: return None
    fd=min((1152/r for r in (44100,48000,32000)),key=lambda v:abs(m["nf"]*v-m["dur"]))
    if abs(m["nf"]*fd-m["dur"])>max(.5,.0015*m["dur"]): return None
    o=np.concatenate([[m["o0"]],m["o0"]+np.cumsum(dl)]) if len(dl) else np.array([m["o0"]]); return np.arange(len(o))*fd,o,m["sz"]
def bytes_of(at,g):
    t,o,size=at; k0=max(0,min(int(np.searchsorted(t,g[0],"right"))-1,len(o)-1)-6); k1=min(len(o),int(np.searchsorted(t,g[1]))+2); return [int(o[k0]),int(o[k1]) if k1<len(o) else int(size),round(float(t[k0]),4)]
def lcs(a,b):
    P=[0]*(len(b)+1)
    for c in a:
        R=[0]
        for i,d in enumerate(b): R.append(max(P[i+1],R[-1],P[i]+(c==d)))
        P=R
    return P[-1]
BL=[c for w in BAS for c in reduce_word(w)]
HAMZA=("rajih_khallad","sufi_khalaf")
BY={("husary_mjw",50):(12.05,12.45),("tablawi_mjw",30):(9.7,10.1),("tablawi_mjw",32):(9.7,10.05),("maher",41):(4.62,5.02),("rajih_khallad",15):(17.75,18.2),("banna_mjw",61):(.1,.3),("maher",86):(2.3,2.72),("tablawi_mjw",54):(22.6,None)}      # start, first word
ENDS={("ayyub",22,77):1193.2,**{("rajih_khallad",s_,a_):t_ for s_,a_,t_ in ((9,129,3778.15),(10,109,2638.3),(11,123,2798.85),(14,52,1380.3),(26,227,2032.5),(28,88,2061.8),(29,69,1438.45),(30,60,1278.38),(35,45,1083.75),(37,182,1278.85),(39,75,1577.0),(40,85,1728.7),(41,54,1256.15),(42,53,1357.12),(43,89,1292.5),(44,59,541.9),(67,30,462.85))},**{("sufi_khalaf",s_,a_):t_ for s_,a_,t_ in ((1,7,43.05),(2,286,7781.05),(9,129,2878.5),(10,109,2264.45),(19,98,1210.95),(37,182,1072.4),(39,75,1406.25),(44,59,436.95),(67,30,394.7))},("qarafi",30,60):1250.5,("rajih_khallad",18,110):2268.05,("minshawi_mjw",49,18):1090.1,("minshawi_mjw",53,62):905.8}
EV={("sufi_khalaf",31):5.55,("sufi_khalaf",45):5.2,("sufi_khalaf",42):8.55}      # joined with the end of the surah before: from here on it is the first word
for rec in sys.argv[1:]:
    P=f"/tmp/rl/new_{rec}.json"; N=json.load(open(P)); D=data(rec); F=files(D); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); ch=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        e=None; at=None
        for s,a in ay:
            if a!=1 or s in (1,): continue
            E=N[str(s)]; g=E["segs"][0]; w=E["w"][0]
            if not g or not w: continue
            J=next((j for j in E.get("jn",[]) if j[0]==1),None); R=J[2] if J and len(J)>2 else (E.get("r") or [None])[0]; new=None; w0=w[0]; keep=False
            if rec in HAMZA and (rec,s) not in BY and (EV.get((rec,s),w0)-g[0]>=.7):      # he reads the surahs without a basmala, joined: the ayah begins with its own first word
                w0=EV.get((rec,s),w0)
                if e is None: z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
                i0,i1=max(0,int((w0-.4)*50)),int((w0+.03)*50); v=e[i0:i1]; mn=v.min(); st=(i0+int(np.nonzero(v<=mn+1.0)[0][-1]))*.02; j_=int(st*50); st=st-.24 if j_>20 and e[j_-14:j_].max()<=mn+6 else st; old=list(g); g[0]=r2(max(g[0],st)); lim=w[1] if len(w)>1 else 1e9; E["w"][0][0]=r2(max(min(w0,lim-.05),g[0]+.02))
                if R:
                    ev=[[E["w"][0][0],0]]+[x for x in R if x[0]>E["w"][0][0]+.02 and x[1]!=-1 and not (x[1]==0 and x[0]<E["w"][0][0]+.6)]; nw=len(w)+(sum(len(x) for x in E["w"][1:J[1]]) if J else 0); plain=[i for _,i in ev]==list(range(nw))
                    if J: J[:]=J[:2]+([] if plain else [ev])
                    else: E["r"][0]=[] if plain else ev
                if E.get("b"):
                    at=at or frames_of(rec,k,F)
                    if at: E["b"][0]=bytes_of(at,g)
                ch.append((s,"first ayah from its own first word",old,"->",list(g),"dB under",int(np.percentile(e[max(0,i0-100):i1+100],80)-mn))); continue
            if (rec,s) in BY: 
                if abs(g[0]-BY[(rec,s)][0])>.09: new,w1=BY[(rec,s)]; keep=w1 is None; w0=w0 if keep else w1
            elif (rec,s) in EV:
                t=EV[(rec,s)]
                if not R or R[0][1]!=-1:
                    ev=[[t_,i] for i,t_ in enumerate(w)] if not J else (R or [[t_,i] for i,t_ in enumerate(w+E["w"][1])]); ev=[[r2(g[0]+.02),-1],[t,0]]+[x for x in ev if x[1]>0 or x[0]>t+.5]
                    E["w"][0][0]=t; ch.append((s,"joined with the surah before, first word at",t))
                    if J: J[:]=J[:2]+[ev]
                    else: E.setdefault("r",[[] for _ in E["segs"]]); E["r"][0]=ev
                continue
            elif w0-g[0]>=.9:
                if e is None: z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
                i0,i1=int((g[0]+.1)*50),int((w0-.02)*50); v=e[i0:i1]; hi=np.percentile(e[max(0,i0-50):i1+200],80); m=v<hi-.6*min(ty,30); q=0; last=None
                for i,x in enumerate(m):
                    q=q+1 if x else 0
                    if q>=15: last=i
                if last is not None:
                    o=last+1
                    while o<len(v) and v[o]<hi-.45*min(ty,30): o+=1
                    on=(i0+o)*.02; b=last
                    while b>0 and m[b-1] and (last-b)<20: b-=1
                    st=max((i0+b)*.02,on-.4); lead=w0-on
                    H=[]
                    for n in "ab":
                        t=z[n+"t"]*.02; c=z[n+"k"]; h_=[int(RED[q_]) for q_ in c[(t>=on-.1)&(t<w0-.1)] if RED[q_]]; f0=lcs(h_,BL); f1=lcs(h_,[c_ for x_ in WORDS[s-1][0][:1] for c_ in reduce_word(x_)]); H.append((len(h_),f0,f1))
                    H=max(H); keep=lead>=.6 and (rec in HAMZA or H[1]>=3 and H[1]>=.5*H[0] and H[1]>H[2])
                    V0=[0,0]
                    for n in "ab":                             # is what lies before the stop a part of the basmala, or of the first word (sab|baha)?
                        t=z[n+"t"]*.02; c=z[n+"k"]; h_=[int(RED[q_]) for q_ in c[(t>=max(.25,g[0]-.05))&(t<on-.1)] if RED[q_]]; V0=[max(V0[0],lcs(h_,BL)),max(V0[1],lcs(h_,[c_ for x_ in WORDS[s-1][0][:1] for c_ in reduce_word(x_)]))]
                    bad=keep and rec not in HAMZA and V0[0]>=3 or not keep and V0[1]>=2 and V0[0]<5 and rec not in HAMZA
                    if st>g[0]+.35 and not bad: new=st; w0=w0 if keep else on+.02
                    ch.append((s,"from",g[0],"to",round(st,2),"voice",round(on,2),"first word",w[0],"->",round(w0,2),"" if new else "(as it is)",H,V0,"LEFT" if bad and st>g[0]+.35 else ""))
            if new is None: continue
            if (rec,s) in BY: ch.append((s,"by hand",g,"->",new,w0))
            g[0]=r2(new); lim=w[1] if len(w)>1 else 1e9
            E["w"][0][0]=r2(max(min(w0,lim-.05),new+.02))
            if R:
                ev=[x for x in R if x[0]>=new-.01 and not (x[1]==0 and x[0]<w0-.02)]; ev=([[r2(new+.02),-1]] if keep else [])+([[E["w"][0][0],0]] if not any(x[1]==0 for x in ev[:2]) else [])+[x for x in ev if x[1]!=-1 or x[0]>w0]
                nw=len(w)+(sum(len(x) for x in E["w"][1:J[1]]) if J else 0); plain=[i for _,i in ev]==list(range(nw))
                if J: J[:]=J[:2]+([] if plain else [ev])
                else: E["r"][0]=[] if plain else ev
            if E.get("b"):
                at=at or frames_of(rec,k,F)
                if at: E["b"][0]=bytes_of(at,g)
        if rec=="rajih_khallad" and (6,165) in ay and "fs" not in N["7"]:      # the letters of Al-A'raf are read in one breath with the end of Al-An'am
            E=N["7"]; f6=N["6"]; g=[4643.98,4653.7]; E["fs"]=[{x:E[x] for x in ("u","dur","sz") if x in E},{x:f6[x] for x in ("u","dur","sz") if x in f6}]; E["f"]=[1]+[0]*(len(E["segs"])-1); E["segs"][0]=g; E["w"][0]=[4644.05]
            if E.get("b"): E["b"][0]=bytes_of(frames_of(rec,k,F),g)
            ch.append((7,"first ayah from the file of surah 6",E["b"][0] if E.get("b") else None))
    import re                                                  # "sadaqa llaahu l-ʿaziim" at the end of a session is no part of the ayah
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); hit=[]; e=None; at=None
        for n in "ab":
            t=z[n+"t"]*.02; c=[(float(x),V[int(q)]) for x,q in zip(t,z[n+"k"]) if RED[q]]; s_="".join(x[1] for x in c)
            for kind_,pat in (("closing formula","(صدق|دق|ق)ٱ?لل?هٱ?ل?عظ"),("seeking of refuge","ذب?ٱ?لل?ه?م?ن?ٱ?لشي?ط[ـٰ]*ن?(ٱ?لرجيم)?"),("basmala","س?مٱ?لل?هٱ?لر?حم?[ـٰ]*ن?ٱ?لر?حيم")):
                for m in re.finditer(pat,s_):
                    x0,x1=c[m.start()][0],c[m.end()-1][0]
                    if x1-x0<8 and not any(abs(x0-h[0])<3 for h in hit): hit.append((x0,x1,kind_))
        if (1,7) in ay and N["1"]["segs"][6] and rec in ("ayyub","bandar","bandar_haram","burhaji","ghamdi","juhani","khalid_ghamdi","maher","shuraim","yasser_haram","yasser_juz"):                  # the amen after Al-Fatiha is no part of it
            E=N["1"]; g=E["segs"][6]; e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)) if e is None else e; J=next((j for j in E.get("jn",[]) if j[1]==7),None); lw=max(x[0] for x in J[2] if x[1]>=0) if J and len(J)>2 else E["w"][6][-1]; q=np.convolve(e,np.ones(9)/9,"same"); best=(0,0)
            for i in range(int((lw+2.6)*50),int((g[1]-.5)*50)):
                dp=min(q[max(0,i-100):i].max(),q[i:min(len(q),int(g[1]*50))].max())-q[i]
                if dp>best[0]+.5: best=(dp,i)
            en={"juhani":51.2}.get(rec) or (best[1]*.02+.06 if best[0]>=8 else None)
            if en and en<g[1]-.3:
                old=list(g); g[1]=r2(en); ch.append((1,7,"without the amen",old,"->",list(g),round(float(best[0]),1)))
                if E.get("b"):
                    at=at or frames_of(rec,k,F)
                    if at: E["b"][6]=bytes_of(at,g)
            elif best[0]>5: ch.append((1,7,"a small dip only",round(best[1]*.02,2),round(float(best[0]),1)))
        for s,a in ay:                                         # the end of a surah read on into the first words of the next one: up to there
            E=N[str(s)]
            if a!=NAY[s-1] or s==114 or not E["segs"][a-1] or not E["w"][a-1]: continue
            g=E["segs"][a-1]; i_=len(E["w"][a-1])-1
            while i_>0 and not letters((s,a,i_)): i_-=1
            r_=(E.get("r") or [None]*400)[a-1]; J=next((j for j in E.get("jn",[]) if j[1]==a),None); lw=E["w"][a-1][i_]; nl=len(letters((s,a,i_)))
            if (s+1,1) in MUQ or rec not in HAMZA+("kurdi",): continue
            goal=[c_ for w_ in range(len(WORDS[s][0])) for c_ in reduce_word(WORDS[s][0][w_])]
            if len(goal)<9: goal+=[c_ for w_ in range(len(WORDS[s][1])) for c_ in reduce_word(WORDS[s][1][w_])]
            goal=goal[:10]; hits=[]
            for n in "ab":
                t=z[n+"t"]*.02; m=(t>lw)&(t<g[1]+.3); L=[(float(x),int(RED[q])) for x,q in zip(t[m],z[n+"k"][m]) if RED[q]]; L=L[max(0,nl-2):]
                cand=[]
                for i in range(len(L)):
                    if L[i][1]!=goal[0]: continue
                    seg=[v for _,v in L[i:i+12]]; q=lcs(seg,goal)
                    if q>=min(6,len(goal)-1) and q>=.6*min(len(seg),len(goal)): cand.append((lcs([v for _,v in L[i:i+len(goal)]],goal),i))
                cand=[x_ for x_ in cand if L[x_[1]][0]<=L[cand[0][1]][0]+2.0]
                if cand: mq=max(cand)[0]; i=max(i_ for q_,i_ in cand if q_>=mq); hits.append((-mq,L[i][0]))      # the last place where it fits best: the last word may hold the same letters (alii|m yaa ayyuhaa)
            if hits:
                tb=min(t_ for q_,t_ in hits if q_<=min(hits)[0]+2); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)) if e is None else e; i0,i1=int((tb-.28)*50),int((tb-.03)*50); en=ENDS.get((rec,s,a)) or (i0+int(np.argmin(e[i0:i1])))*.02; old=list(g)
                if en>lw+.2 and en<g[1]-.1:
                    g[1]=r2(en)
                    if r_: ev=[x for x in r_ if x[0]<en]; ok_={i for _,i in ev}>=set(range(i_+1)); E["r"][a-1]=([] if [i for _,i in ev]==list(range(len(E["w"][a-1]))) else ev) if ok_ else r_
                    if J and len(J)>2: J[2]=[x for x in J[2] if x[0]<en]
                    if E.get("b"):
                        at=at or frames_of(rec,k,F)
                        if at: E["b"][a-1]=bytes_of(at,g)
                    ch.append((s,a,"end before the next surah",old,"->",list(g),"last word",lw,"its first letter",round(tb,2),-min(hits)[0]))
        for s,a in ay:                                         # the end of a surah read in one breath with the basmala of the next: up to the b
            E=N[str(s)]
            if a!=NAY[s-1] or not E["segs"][a-1] or not E["w"][a-1]: continue
            g=E["segs"][a-1]; tb=[]; lw=E["w"][a-1][-1]
            for n in "ab":
                t=z[n+"t"]*.02; c=[(float(x),V[int(q)]) for x,q in zip(t,z[n+"k"]) if RED[q]]; s_="".join(x[1] for x in c); tb+=[c[m.start()][0] for m in re.finditer("بسمٱ?لل",s_) if lw+.25<c[m.start()][0]<g[1]+.1]
            if (rec,s,a) in ENDS and g[1]>ENDS[(rec,s,a)]+.1: tb=[ENDS[(rec,s,a)]+.02]
            if tb:
                e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)) if e is None else e; t0=min(tb); i0,i1=int((t0-.4)*50),int((t0+.02)*50); en=ENDS.get((rec,s,a)) or (i0+int(np.argmin(e[i0:i1])))*.02; old=list(g)
                if en>lw+.2 and en<g[1]-.1:
                    g[1]=r2(en)
                    if (E.get("r") or [None]*400)[a-1]: ev=[x for x in E["r"][a-1] if x[0]<en]; E["r"][a-1]=[] if [i for _,i in ev]==list(range(len(E["w"][a-1]))) else ev
                    for j in E.get("jn",[]):
                        if j[1]==a and len(j)>2: j[2]=[x for x in j[2] if x[0]<en]
                    if E.get("b"):
                        at=at or frames_of(rec,k,F)
                        if at: E["b"][a-1]=bytes_of(at,g)
                    ch.append((s,a,"end before the next basmala",old,"->",list(g)))
        for x0,x1,kind_ in sorted(hit):
            w=[(s,a) for s,a in ay if N[str(s)]["segs"][a-1] and N[str(s)]["segs"][a-1][0]<x0+.35 and N[str(s)]["segs"][a-1][1]>x0+.35]
            if not w or w[0] in ((69,33),(27,30),(16,98),(3,36),(1,1)) or kind_=="basmala" and w[0][1]==1: continue
            s,a=w[0]; E=N[str(s)]; g=E["segs"][a-1]; e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4)) if e is None else e; old=list(g); hi=np.percentile(e[int(max(0,x0-6)*50):int((x1+2)*50)],80); th=hi-.6*min(ty,30)
            def stop(i,step,far):                              # the nearest quiet of .3 s
                q=0
                for j in range(i,i+step*far,step):
                    if not 0<=j<len(e): return None
                    q=q+1 if e[j]<th else 0
                    if q>=15: return (j,j+14) if step<0 else (j-14,j)
                return None
            if x0-g[0]>4:
                r=stop(int((x0-.05)*50),-1,220)
                if r is None: ch.append((s,a,kind_+", but no stop before it",x0)); continue
                j=r[0]
                while j>0 and e[j-1]<th: j-=1
                en=min(j*.02+1.2,(r[1]+1)*.02-.05); R0_=[x for x in ((E.get("r") or [None]*400)[a-1] or [[t,i] for i,t in enumerate(E["w"][a-1])]) if x[1]>=0]; got={i for t,i in R0_ if t<en-.1}
                if len(got)<len(E["w"][a-1]): ch.append((s,a,kind_+", but the last word comes later",x0,en,R0_[-3:])); continue
                g[1]=r2(en)
                if (E.get("r") or [None]*400)[a-1]:
                    ev=[x for x in E["r"][a-1] if x[0]<en]; E["r"][a-1]=[] if [i for _,i in ev]==list(range(len(E["w"][a-1]))) else ev
            else:
                r=stop(int((x1+.2)*50),1,300)
                if r is None: ch.append((s,a,kind_+" at the beginning, no stop after it")); continue
                o=r[1]
                while o<len(e) and e[o]<th: o+=1
                on=o*.02; g[0]=r2(on-.4); R=(E.get("r") or [None]*400)[a-1] or [[t,i] for i,t in enumerate(E["w"][a-1])]; ev=[x for x in R if x[0]>=on-.3]; ev=ev if ev and ev[0][1]==0 else [[on,0]]+ev; ev[0]=[r2(max(ev[0][0],on)),0]; ft={}
                for t_,i_ in ev:
                    if i_>=0: ft.setdefault(i_,t_)
                E["w"][a-1]=[ft.get(i,E["w"][a-1][i]) for i in range(len(E["w"][a-1]))]
                if E.get("r"): E["r"][a-1]=[] if [i for _,i in ev]==list(range(len(E["w"][a-1]))) else ev
            if E.get("b"):
                at=at or frames_of(rec,k,F)
                if at: E["b"][a-1]=bytes_of(at,g)
            ch.append((s,a,kind_,round(x0,1),"piece",old,"->",list(g),"last word",E["w"][a-1][-1]))
    if ch: print(rec,len(ch),*ch,sep="\n    ",flush=True)
    if os.environ.get("WRITE"): json.dump(N,open(P,"w"),ensure_ascii=False,separators=(",",":"))
