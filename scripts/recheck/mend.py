"""mend.py split|join|last <rec>...: the last corrections found by looking at every border once more (quiet.py, pauses.py, depthchk.py, short.py, bump2.py, tailvoice.py)
split: joined ayahs between which he does stop (the last letter of a long held word was heard too early) are cut there
join:  ayahs that were cut although he reads on (the nn or mm of the next word, or a closed t, was taken for the stop)
last:  borders set by hand. WRITE=1 writes."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
_src=open("/tmp/rl/hand.py").read(); _d={"os":os,"np":np,"json":json}; exec(_src[_src.index("def frames_of"):_src.index("def lcs")],_d); frames_of,bytes_of=_d["frames_of"],_d["bytes_of"]
TB=json.load(open("/tmp/rl/mend.json"))          # {"join":{rec:{"s:a":time or [time, first word]}}, "last":{rec:{"s:a":time or [end of the one before, start, first word]}}, "nosplit":[...], "split":{rec:[..]}}
MJW=("banna_mjw","minshawi_mjw","basit_mjw","husary_mjw","tablawi_mjw","husary","ranjdar")
class Rec:
    def __init__(s_,rec):
        s_.rec=rec; s_.P=f"/tmp/rl/new_{rec}.json"; s_.N=json.load(open(s_.P)); s_.F=files(data(rec)); s_.ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); s_.key={(s,a):k for k,(u,d,ay) in enumerate(s_.F) for s,a in ay}; s_.Z={}; s_.AT={}; s_.log=[]; s_.url={u:k for k,(u,d,ay) in enumerate(s_.F)}
    def lev(s_,k):
        if k not in s_.Z:
            z=np.load(f"/tmp/rl/lab2/{s_.rec}/{k}.npz"); H=[]
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
            s_.Z[k]=(np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"),H)
        return s_.Z[k]
    def bytes(s_,s,*ay):
        E=s_.N[str(s)]
        if not E.get("b"): return
        if len(ay)>1 and "fs" in E:
            for a in ay: s_.bytes(s,a)
            return
        k=s_.url.get(E["fs"][E["f"][ay[0]-1]]["u"]) if "fs" in E else s_.key.get((s,ay[0]))
        if k is None: return
        if k not in s_.AT: s_.AT[k]=frames_of(s_.rec,k,s_.F)
        if s_.AT[k]:
            for a in ay:
                if E["segs"][a-1]: E["b"][a-1]=bytes_of(s_.AT[k],E["segs"][a-1])
    def group(s_,s,a): return next((j for j in s_.N[str(s)].get("jn",[]) if j[0]<=a<=j[1]),None)
    def events(s_,s,p,q):
        """the word starts of the ayahs p..q (one group, or one ayah) as [time, number of the word counted from the first word of p]"""
        E=s_.N[str(s)]; J=s_.group(s,p)
        if J and len(J)>2: return [list(x) for x in J[2]]
        if p==q and E.get("r") and E["r"][p-1]: return [list(x) for x in E["r"][p-1]]
        o=[]; n=0
        for a in range(p,q+1): o+=[[t,n+i] for i,t in enumerate(E["w"][a-1])]; n+=len(E["w"][a-1])
        return o
    def put(s_,s,p,q,ev):
        """write the events back: plain ones need no list"""
        E=s_.N[str(s)]; nw=[len(E["w"][a-1]) for a in range(p,q+1)]; plain=[i for _,i in ev]==list(range(sum(nw)))
        if plain:
            i=0
            for a in range(p,q+1): E["w"][a-1]=[r2(ev[i+x][0]) for x in range(nw[a-p])]; i+=nw[a-p]
        E["jn"]=[j for j in E.get("jn",[]) if j[1]<p or j[0]>q]
        if q>p: E["jn"].append([p,q]+([] if plain else [ev])); E["jn"].sort()
        if E.get("r"):
            for a in range(p,q+1): E["r"][a-1]=[]
        if q==p and not plain:
            E.setdefault("r",[[] for _ in E["segs"]]); E["r"][p-1]=ev
        if not E["jn"]: del E["jn"]
    def save(s_):
        if os.environ.get("WRITE"): json.dump(s_.N,open(s_.P,"w"),ensure_ascii=False,separators=(",",":"))
def split(R):
    hand=set(TB.get("split",{}).get(R.rec,[])); no=set(TB.get("nosplit",{}).get(R.rec,[])); n=0
    for q_,v in TB.get("far",{}).get(R.rec,{}).items():           # an ayah whose piece lacked whole breaths: [start, end, times of the first words]
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; old=E["segs"][a-1][:]; E["segs"][a-1]=[v[0],v[1]]
        for i,t in enumerate(v[2]): E["w"][a-1][i]=t
        if any(y<=x for x,y in zip(E["w"][a-1],E["w"][a-1][1:])): raise SystemExit(f"order of the words {R.rec} {q_}")
        R.bytes(s,a); n+=1; R.log.append((q_,"whole piece",old,"->",E["segs"][a-1]))
    for q_,v in TB.get("names",{}).get(R.rec,{}).items():         # words of a group that had a wrong name: {"s:first ayah": [[time, "ayah.word" or null to leave it out, new time or null], ...]}
        s,p=map(int,q_.split(":")); E=R.N[str(s)]; J=R.group(s,p)
        if not J or J[0]!=p: raise SystemExit(f"names by hand: no group {R.rec} {q_}")
        q=J[1]; ev=R.events(s,p,q); cnt=[len(E["w"][x-1]) for x in range(p,q+1)]; old=len(ev)
        for t,nm,t2 in v:
            i=min(range(len(ev)),key=lambda i:abs(ev[i][0]-t))
            if abs(ev[i][0]-t)>.08: raise SystemExit(f"names by hand: no word there {R.rec} {q_} {t} {ev[i]}")
            if nm is None: ev.pop(i); continue
            x,y=map(int,nm.split(".")); ev[i]=[t if t2 is None else t2,sum(cnt[:x-p])+y-1]
        if any(b[0]<=a_[0] for a_,b in zip(ev,ev[1:])): raise SystemExit(f"names by hand: order {R.rec} {q_}")
        oo=0
        for x in range(p,q+1):
            E["w"][x-1]=[next(t for t,i in ev if i==oo+g) for g in range(cnt[x-p])]
            if x>p: b=r2(E["w"][x-1][0]-.02); E["segs"][x-2][1]=b; E["segs"][x-1][0]=b
            oo+=cnt[x-p]
        R.put(s,p,q,ev); R.bytes(s,*range(p,q+1)); n+=1; R.log.append((q_,"names by hand (done)",old,"->",len(ev)))
    for q_,v in TB.get("cut",{}).get(R.rec,{}).items():           # joined by mistake: [end of the one before, start, first word]
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; J=R.group(s,a)
        if not J or J[0]==a: R.log.append((q_,"is not joined")); continue
        if len(J)>2 and [i for _,i in J[2]]!=list(range(len(J[2]))):
            ev=[list(x) for x in J[2]]
        else: ev=R.events(s,J[0],J[1])
        off=sum(len(E["w"][x-1]) for x in range(J[0],a)); i=[i for i,x in enumerate(ev) if x[1]==off]
        if len(i)!=1 or any(x[1]>=off for x in ev[:i[0]]) or any(x[1]<off for x in ev[i[0]:]): raise SystemExit(f"cut by hand {R.rec} {q_} {i}")
        i=i[0]; A_=ev[:i]; B_=[[t,x-off] for t,x in ev[i:]]; B_[0][0]=v[2]; old=(E["segs"][a-2][1],ev[i][0])
        if A_[-1][0]>=v[0] or len(B_)>1 and B_[1][0]<=v[2]: raise SystemExit(f"cut by hand: order {R.rec} {q_} {A_[-1]} {B_[:2]} {v}")
        E["segs"][a-2][1],E["segs"][a-1][0]=v[0],v[1]; p,q=J[0],J[1]; R.put(s,p,a-1,A_); R.put(s,a,q,B_); R.bytes(s,a-1,a); n+=1; R.log.append((q_,"cut by hand",old,"->",v))
    for s_ in sorted(R.N,key=lambda x:int(x) if x.isdigit() else 999):
        if not s_.isdigit(): continue
        s=int(s_); E=R.N[s_]
        if "fs" in E: continue
        for a in range(2,NAY[s-1]+1):
            J=R.group(s,a)
            if not J or not J[0]<a or f"{s}:{a}" in no or R.rec in MJW and f"{s}:{a}" not in hand: continue
            k=R.key.get((s,a))
            if k is None: continue
            e,H=R.lev(k); p,q=J[0],J[1]; ev=R.events(s,p,q); off=sum(len(E["w"][x-1]) for x in range(p,a)); tr=[i for i in range(len(ev)-1) if ev[i][1]==off-1 and ev[i+1][1]==off or ev[i][1]==off-2 and ev[i+1][1]==off and not letters((s,a-1,len(E["w"][a-2])-1))]
            if len(tr)!=1: continue
            i=tr[0]
            if any(x[1]>=off for x in ev[:i+1]) or any(x[1]<off for x in ev[i+1:]): continue      # he goes back over the border
            tl,tt=ev[i][0],ev[i+1][0]; nx=ev[i+2][0] if i+2<len(ev) else tt+2.0
            lo=max(int((tl+.1)*50),int((tt-2.2)*50)); hi_=min(int((min(nx,tt+3.5))*50),len(e))
            if hi_-lo<12: continue
            hi=np.percentile(e[max(0,lo-250):hi_+250],80); v=e[lo:hi_]<hi-.5*min(R.ty,45); best=(0,0,0); j=0
            while j<len(v):
                if v[j]:
                    z=j
                    while z+1<len(v) and (v[z+1] or v[z+2:z+4].any()): z+=1
                    best=max(best,(z+1-j,j,z+1)); j=z+1
                else: j+=1
            q0,q1=(lo+best[1])*.02,(lo+best[2])*.02; dep=hi-e[lo+best[1]:lo+best[2]].min() if best[0] else 0
            if q1-q0<.3 or dep<.62*min(R.ty,45): continue
            f=[int(c_) for x in range(min(3,len(E["w"][a-1]))) for c_ in letters((s,a,x))][:3]; li=len(E["w"][a-2])-1
            while li>0 and not letters((s,a-1,li)): li-=1
            l=[int(c_) for c_ in letters((s,a-1,li))]; bad=""
            for h,t in H:                                       # is the first word read before the quiet, or the end of the last word after it?
                x=[int(c) for c in h[(t>=tt-.05)&(t<q0+.12)]]
                if tt<q0-.1 and any(x[y:y+2]==f[:2] for y in range(len(x)-1)): bad="first word before the quiet"
                y1=[(float(b),int(c)) for c,b in zip(h[(t>q1+.03)&(t<q1+1.2)],t[(t>q1+.03)&(t<q1+1.2)])]
                if len(l)>1 and len(y1)>=1:
                    seq=[c for _,c in y1]
                    for m in range(min(4,len(l)),0,-1):
                        if seq[:m]==l[-m:] and seq[:m]!=f[:m] and (m>1 or l[-1]!=f[0]): bad="end of the word after the quiet"; break
            if bad and f"{s}:{a}" not in hand: R.log.append((f"{s}:{a}",round(tt,2),"left:",bad,round(q0,2),round(q1,2))); continue
            c=r2(max(q0+.06,q1-.42)); on=q1; old=(E["segs"][a-2][1],tt)
            A_=ev[:i+1]; B_=[[t,x-off] for t,x in ev[i+1:]]
            if B_[0][0]<on-.02 or B_[0][0]>on+.35: B_[0][0]=r2(min(on+.02,(B_[1][0]-.04) if len(B_)>1 else on+.02))
            if A_[-1][0]>=c: continue
            E["jn"]=[j for j in E["jn"] if j is not J]; E["segs"][a-2][1]=c; E["segs"][a-1][0]=c
            if len(ev)!=off+sum(len(E["w"][x-1]) for x in range(a,q+1)) or True:
                R.put(s,p,a-1,A_); R.put(s,a,q,B_)
            E["w"][a-1][0]=r2(max(B_[0][0],c+.02)); R.bytes(s,a-1,a); n+=1; R.log.append((f"{s}:{a}","split at",c,"was",old,"quiet",round(q0,2),round(q1,2),"first word",E["w"][a-1][0]))
    return n
def trim(R):
    """a melody read before an audience: he reads the ayahs one by one, waits, and then reads all of them in one breath. The last whole reading is enough"""
    if R.rec not in ("tablawi_mjw","minshawi_mjw","banna_mjw"): return 0
    n=0
    for s_ in sorted((x for x in R.N if x.isdigit()),key=int):
        s=int(s_); E=R.N[s_]
        if "fs" in E: continue
        for J in list(E.get("jn",[])):
            if len(J)<3: continue
            p,q=J[0],J[1]; ev=[list(x) for x in J[2]]; cnt=[len(E["w"][a-1]) for a in range(p,q+1)]; tot=sum(cnt); k=0
            for z in range(len(ev)-1,0,-1):
                if ev[z][1] in (0,1) and {i for _,i in ev[z:]}|({0} if ev[z][1]==1 else set())>=set(range(tot)) and ev[z][1]<ev[z-1][1]: k=z; break
            if not k: continue
            kf=R.key.get((s,p)); e,H=R.lev(kf); t=ev[k][0]; i1=int((t+.35)*50); i0=max(int((ev[k-1][0]+.1)*50),int((t-14)*50))
            hi=np.percentile(e[max(0,i1-400):i1+400],80); v=e[i0:i1]<hi-.55*min(R.ty,45); S=[]; j=0
            while j<len(v):
                if v[j]:
                    z=j
                    while z+1<len(v) and (v[z+1] or v[z+2:z+5].any()): z+=1
                    S.append((j,z+1)); j=z+1
                else: j+=1
            S=[x for x in S if x[1]-x[0]>=15]                   # .3 s of quiet at least: he has stopped before it
            if not S: R.log.append((f"{s}:{p}-{q}","earlier reading left: no quiet before the last one",round(t,2))); continue
            a0,a1=(i0+S[-1][0])*.02,(i0+S[-1][1])*.02; c=r2(max(a0+.06,a1-.42)); E2=ev[k:]
            if E2[0][1]==1: E2=[[r2(a1+.02),0]]+E2
            if E2[0][0]<c+.02 or E2[0][0]>a1+.6: E2[0][0]=r2(min(a1+.02,E2[1][0]-.04) if len(E2)>1 else a1+.02)
            if any(y[0]<=x[0] for x,y in zip(E2,E2[1:])) or E2[0][0]<c: R.log.append((f"{s}:{p}-{q}","earlier reading left: order",E2[:3],c)); continue
            old=E["segs"][p-1][0]; E["segs"][p-1][0]=c; off=0
            for x in range(p,q+1):
                m=cnt[x-p]; E["w"][x-1]=[next(y for y,i in E2 if i==off+u) for u in range(m)]
                if x>p: b=r2(E["w"][x-1][0]-.02); E["segs"][x-2][1]=b; E["segs"][x-1][0]=b
                off+=m
            R.put(s,p,q,E2); R.bytes(s,*range(p,q+1)); n+=1; R.log.append((f"{s}:{p}-{q}","last whole reading only: starts",old,"->",c,"first word",E2[0][0],"words",len(ev),"->",len(E2)))
    return n
def part(R):
    """joined ayahs of which he also gives a reading with a stop before and after: each part gets its own reading, so that the group is as small as the recording allows"""
    from quiet import match
    n=0; ty=min(R.ty,45); DEP=.6*ty if ty>=26 else .8*ty; no=set(TB.get("nopart",{}).get(R.rec,[]))
    for s_ in sorted((x for x in R.N if x.isdigit()),key=int):
        s=int(s_); E=R.N[s_]
        if "fs" in E: continue
        for J in list(E.get("jn",[])):
            p,q=J[0],J[1]; kf=R.key.get((s,p))
            if kf is None or f"{s}:{p}" in no: continue
            e,H=R.lev(kf); ev=[x for x in R.events(s,p,q)]; cnt=[len(E["w"][a-1]) for a in range(p,q+1)]; off=[0]
            for c in cnt: off.append(off[-1]+c)
            tot=off[-1]; ayo=lambda i:next(x for x in range(len(cnt)) if i<off[x+1]); wl=[letters((s,p+x,i)) for x in range(len(cnt)) for i in range(cnt[x])]
            def quiet(t0,t1):
                i0,i1=int(t0*50),int(t1*50)
                if i1-i0<8: return None
                hi=np.percentile(e[max(0,i0-1000):i1+1000],88); v=e[i0:i1]<hi-DEP; best=(0,0,0); j=0
                while j<len(v):
                    if v[j]:
                        z=j
                        while z+1<len(v) and (v[z+1] or v[z+2:z+4].any()): z+=1
                        best=max(best,(z+1-j,j,z+1)); j=z+1
                    else: j+=1
                return ((i0+best[1])*.02,(i0+best[2])*.02) if best[0]>=(20 if ty>=26 else 14) else None
            def stops(ev):
                S=[(None,None)]
                for i in range(len(ev)-1):
                    x=quiet(ev[i][0]+.1,min(ev[i+1][0]+.3,ev[i+2][0]-.05 if i+2<len(ev) else 1e9)); S.append(x if x and abs(x[1]-ev[i+1][0])<=.5 else None)      # the next word follows at once
                return S+[(None,None)]
            S=stops(ev); fixed=[]
            # one word right after a stop, and then an earlier word without a stop: the word was named wrongly
            i=1
            while i<len(ev)-1:
                if S[i] and not S[i+1] and 0<=ev[i+1][1]<=ev[i][1] and ev[i][1]>=0:
                    t,m=ev[i][0],ev[i+1][1]; gap=ev[i+1][0]-t; dur={}
                    for x in range(i): dur[ev[x][1]]=ev[x+1][0]-ev[x][0] if not S[x+1] else S[x+1][0]-ev[x][0]
                    from breaths import globs
                    nx=next((z for z in range(i+1,len(ev)) if S[z]),len(ev)); t1_=S[nx][0] if nx<len(ev) and S[nx][0] else ev[-1][0]+2; best=(-1e9,m)
                    for k in range(m,max(-1,m-9),-1):                      # which word did he begin again with? The letters of the whole breath tell
                        tx=[int(c_) for x in list(range(k,m))+[y for _,y in ev[i+1:nx] if y>=0] for c_ in wl[x]]; sc=0
                        for h,tt in H:
                            q_=h[(tt>=S[i][1]-.1)&(tt<t1_+.25)]
                            if len(q_)>=4: sc+=globs(q_.astype(np.uint8),np.array(tx,np.uint8))
                        d=sum(dur.get(x,.6) for x in range(k,m)); sc-=1.5*abs(np.log(max(.12,gap)/max(.12,d))) if k<m else (0 if gap<.35 else 1.5*np.log(gap/.35))
                        best=max(best,(sc,k))
                    tx=[int(c_) for x in [y for _,y in ev[i:nx] if y>=0] for c_ in wl[x]]; own_=sum(globs(q_.astype(np.uint8),np.array(tx,np.uint8)) for q_ in [h[(tt>=S[i][1]-.1)&(tt<t1_+.25)] for h,tt in H] if len(q_)>=4)
                    if best[0]<own_+2.5: i+=1; continue
                    k=best[1]; d=[max(.15,dur.get(x,.6)) for x in range(k,m)]; tt=t; new=[]
                    for x,y in zip(range(k,m),d): new.append([r2(tt),x]); tt+=y*gap/sum(d)
                    old=ev[i][1]; ev=ev[:i]+(new+ev[i+1:] if new else [[t,m]]+ev[i+2:]); fixed.append((f"{p+ayo(old)}.{old-off[ayo(old)]+1}",t,"is",f"{p+ayo(k)}.{k-off[ayo(k)]+1}",round(best[0],1))); S=stops(ev)
                i+=1
            L=len(ev); st=[i for i in range(L+1) if S[i]]; rd={}
            for ui,u in enumerate(st[:-1]):
                if ev[u][1] not in off[:-1]: continue
                x=off.index(ev[u][1]); seen=set()
                for v in st[ui+1:]:
                    seen|={i for _,i in ev[u:v]}; l=ev[v-1][1]
                    if any(0<=i<off[x] for i in seen): break
                    if l<0: continue
                    y=ayo(l); lw=off[y+1]-1
                    while lw>off[y] and not wl[lw]: lw-=1
                    if l>=lw and max(seen)<off[y+1] and seen>=set(i for i in range(off[x],off[y+1]) if wl[i]): rd.setdefault((x,y),[]).append((u,v))
            N_=len(cnt); f=[(0,[])]+[None]*N_
            for y in range(N_):
                for x in range(y+1):
                    if f[x] is not None and (x,y) in rd and (f[y+1] is None or f[x][0]+1>f[y+1][0]): f[y+1]=(f[x][0]+1,f[x][1]+[(x,y)])
            if R.ty<26 and not fixed: continue                   # in the mosque the echo hides the difference: nothing is cut there
            if not f[N_] or f[N_][0]<2 and not (len(rd.get((0,N_-1),[]))>1 or fixed): 
                if fixed: R.log.append((f"{s}:{p}-{q}","names only",fixed))
                continue
            B=[]; ok=True
            for x,y in f[N_][1]:
                c=[]
                for u,v in rd[(x,y)]:
                    a0=E["segs"][p-1][0] if u==0 else r2(max(S[u][0]+.06,S[u][1]-.42)); a1=E["segs"][q-1][1] if v==L else r2(min(S[v][0]+.6,max(S[v][0]+.06,S[v][1]-.42))); E2=[[t,i-off[x]] if i>=0 else [t,i] for t,i in ev[u:v]]
                    if u and (E2[0][0]<a0+.02 or E2[0][0]>S[u][1]+.5): E2[0][0]=r2(min(S[u][1]+.02,E2[1][0]-.04) if len(E2)>1 else S[u][1]+.02)
                    if E2[0][0]<a0 or any(g[0]<=h[0] for h,g in zip(E2,E2[1:])) or E2[-1][0]>=a1: continue
                    c.append((-sum(1 for h,g in zip(E2,E2[1:]) if g[1]<=h[1] and g[1]>=0),u,a0,a1,E2))      # the fewest repeats, then the last one
                if not c: ok=False; break
                B.append((x,y)+max(c)[2:])
            if not ok: R.log.append((f"{s}:{p}-{q}","left: order")); continue
            if R.rec not in ("tablawi_mjw","minshawi_mjw","banna_mjw") and sum(len(x[4]) for x in B)<len(ev):      # elsewhere nothing he reads is left out
                if fixed: R.log.append((f"{s}:{p}-{q}","names only",fixed))
                continue
            old=[E["segs"][a-1][:] for a in range(p,q+1)]
            for x,y,a0,a1,E2 in B:
                oo=0; E["segs"][p+x-1][0]=a0; E["segs"][p+y-1][1]=a1
                for z in range(x,y+1):
                    E["w"][p+z-1]=[next((t for t,i in E2 if i==oo+g),None) for g in range(cnt[z])]; w=E["w"][p+z-1]
                    for g in range(len(w)-1,-1,-1):                        # a sign without letters gets a place too
                        if w[g] is None: w[g]=r2((w[g+1] if g+1<len(w) else a1)-.02)
                    if z>x: b=r2(w[0]-.02); E["segs"][p+z-2][1]=b; E["segs"][p+z-1][0]=b
                    oo+=cnt[z]
                R.put(s,p+x,p+y,E2)
            R.bytes(s,*range(p,q+1)); n+=1; R.log.append((f"{s}:{p}-{q}","parts",[f"{p+x}-{p+y}" if y>x else str(p+x) for x,y,*_ in B],"readings",[len(rd[(x,y)]) for x,y,*_ in B],"from",[(a0,a1) for _,_,a0,a1,_ in B],"was",old,"fixed",fixed))
    return n
def still(R):
    """pieces that begin or end with seconds of silence (often with a little noise in it: a breath, a page)"""
    n=0
    if R.ty<26: return 0
    for s_ in sorted((x for x in R.N if x.isdigit()),key=int):
        s=int(s_); E=R.N[s_]
        if "fs" in E: continue
        for a in range(1,NAY[s-1]+1):
            g=E["segs"][a-1]; k=R.key.get((s,a))
            if not g or k is None: continue
            J=R.group(s,a); e,H=R.lev(k)
            i0,i1=max(0,int(g[0]*50)),min(len(e),int(g[1]*50)); hi=np.percentile(e[max(0,i0-500):i1+500],85); fl=np.percentile(e[max(0,i0-1500):i1+1500],3); th=min(hi-22,max(fl+12,hi-42)); v=e[i0:i1]<th; S=[]; j=0
            while j<len(v):                                    # real silence: hardly louder than the quietest of the minute around
                if v[j]:
                    z=j
                    while z+1<len(v) and (v[z+1] or v[z+2:z+5].any() and e[i0+z+1]<th+7): z+=1
                    if z+1-j>=15: S.append(((i0+j)*.02,(i0+z+1)*.02))
                    j=z+1
                else: j+=1
            if not S: continue
            B=[]; c=g[0]
            for x0,x1 in S:
                if x0-c>.04: B.append((c,x0))
                c=max(c,x1)
            if g[1]-c>.04: B.append((c,g[1]))
            L=lambda b:sum(int(((t>=b[0]-.05)&(t<=b[1]+.25)).sum()) for _,t in H)
            top=lambda b:float(np.max(e[int(b[0]*50):int(b[1]*50)+1])) if int(b[1]*50)<len(e) else hi
            w=E["w"][a-1]
            if (not J or a==J[0]) and w and len(B)>1:
                i=0
                while i<len(B)-1 and B[i][1]-B[i][0]<.7 and top(B[i])<hi-12 and L(B[i])<=2 and B[i+1][0]-B[i][1]>.6: i+=1
                on=B[i][0]
                if on-g[0]>.95:
                    old=(g[0],w[0]); ev=J[2] if J and len(J)>2 else (E["r"][a-1] if not J and E.get("r") and E["r"][a-1] else None); nx=ev[1][0] if ev and len(ev)>1 else w[1] if len(w)>1 else g[1]
                    if on+.02<nx-.04: 
                        g[0]=r2(on-.42); t=r2(max(w[0],on-.02)) if w[0]<on+1.5 else w[0]; w[0]=t
                        if ev and ev[0][0]<t: ev[0][0]=t
                        R.bytes(s,a); n+=1; R.log.append((f"{s}:{a}","began in the silence",old,"->",(g[0],t)))
                    else: R.log.append((f"{s}:{a}","begins in the silence, but the second word is there too",old,"voice",round(on,2),"second word",nx))
            if (not J or a==J[1]) and len(B)>1:
                i=len(B)-1; lw=J[2][-1][0] if J and len(J)>2 else E["r"][a-1][-1][0] if E.get("r") and E["r"][a-1] else w[-1] if w else 0
                while i>0 and B[i][1]-B[i][0]<.7 and top(B[i])<hi-12 and L(B[i])<=2 and B[i][0]-B[i-1][1]>.6 and lw<B[i][0]-.3: i-=1
                en=B[i][1]
                if g[1]-en>3.2 and en>lw+.2:
                    fl=np.percentile(e[max(0,int(en*50)-1500):int(en*50)+1500],3); q=e[int(en*50):int(g[1]*50)]; z=np.flatnonzero(q>fl+12); soft=(z[-1]*.02 if len(z) and i==len(B)-1 else 0)
                    if g[1]-en-soft>2.6: old=g[1]; g[1]=r2(en+soft+1.8); R.bytes(s,a); n+=1; R.log.append((f"{s}:{a}","ended in the silence",old,"->",g[1]))
    return n
def noise(R):
    """the same where the hearers are heard in the pause: his first word stands far behind the beginning of the piece, or his last sound far before its end"""
    from breaths import silences
    n=0
    if R.ty<26: return 0
    ZS={}
    for s_ in sorted((x for x in R.N if x.isdigit()),key=int):
        s=int(s_); E=R.N[s_]
        if "fs" in E: continue
        for a in range(1,NAY[s-1]+1):
            g=E["segs"][a-1]; k=R.key.get((s,a)); w=E["w"][a-1]
            if not g or k is None or not w: continue
            J=R.group(s,a); e,H=R.lev(k); ev=J[2] if J and len(J)>2 else (E["r"][a-1] if not J and E.get("r") and E["r"][a-1] else None); i0,i1=int(g[0]*50),min(len(e),int(g[1]*50)); hi=np.percentile(e[max(0,i0-500):i1+500],85)
            if (not J or a==J[0]) and w[0]-g[0]>.95 and not (ev and ev[0][0]<w[0]-.05):
                i=min(len(e)-1,int((w[0]+.06)*50)); lo=max(i0,i-33); th=hi-28; on=i
                while on>lo and (e[on-1]>th or e[max(0,on-3):on-1].max()>th): on-=1
                q=e[i0:max(i0+1,on-4)]
                if len(q)>20 and np.mean(q>hi-14)<.04:
                    old=(g[0],w[0]); t=on*.02; g[0]=r2(t-.42); w[0]=r2(min(max(t-.02,g[0]+.02),(w[1]-.05) if len(w)>1 else 1e9))
                    if ev: ev[0][0]=w[0]
                    R.bytes(s,a); n+=1; R.log.append((f"{s}:{a}","began in the noise of the pause",old,"->",(g[0],w[0])))
            if not J or a==J[1]:
                if k not in ZS: ZS[k]=silences(e,R.ty,.3)
                S=[x for x in ZS[k] if x[0]<g[1] and x[1]>=g[1]-.12]; lw=ev[-1][0] if ev else w[-1]
                if S and g[1]-S[-1][0]>3.0 and S[-1][0]>lw+.2:
                    en=S[-1][0]
                    if not any(((t>en+.4)&(t<g[1]-.1)).any() for _,t in H) or np.mean(e[int((en+1.2)*50):i1]>hi-36)<.05: old=g[1]; g[1]=r2(en+1.8); R.bytes(s,a); n+=1; R.log.append((f"{s}:{a}","ended in the noise of the pause",old,"->",g[1]))
    return n
def edge(R):
    """borders inside joined ayahs: the first letter of the ayah stands before the border, or the last one of the ayah before still after it: the border is put between the two"""
    from quiet import match
    n=0
    for s_ in sorted((x for x in R.N if x.isdigit()),key=int):
        s=int(s_); E=R.N[s_]
        if "fs" in E: continue
        for J in E.get("jn",[]):
            off=0
            for a in range(J[0]+1,J[1]+1):
                off+=len(E["w"][a-2]); k=R.key.get((s,a))
                if k is None or f"{s}:{a}" in TB.get("join",{}).get(R.rec,{}): continue
                g0=E["segs"][a-1][0]; w=E["w"][a-1]; pw=E["w"][a-2]; e,H=R.lev(k)
                f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]; l=[int(c_) for q in range(max(0,len(pw)-3),len(pw)) for c_ in letters((s,a-1,q))][-6:]
                pre=J[2][[i for i,x in enumerate(J[2]) if abs(x[0]-w[0])<.03 and x[1]==off][0]-1][0] if len(J)>2 and any(abs(x[0]-w[0])<.03 and x[1]==off for x in J[2]) else pw[-1]
                X=[]
                for h,t in H:
                    x=match(h,t,f,max(g0-.8,pre+.1),g0+1.6,True); y=match(h,t,l,max(g0-2,pre-.6),g0+.8,False)
                    x=x[0]-.12*x[1] if x and x[1]<=1 else None; y=y[0]+.12*y[1] if y and y[1]<=1 else None
                    if x is not None and y is not None and y>=x: y=None if x<g0+.05 else y; x=None if y is not None else x
                    X.append((x,y))
                fs=[x for x,_ in X if x is not None]; ls=[y for _,y in X if y is not None]; nx=w[1] if len(w)>1 else E["segs"][a-1][1]
                F=min(fs) if fs else None; L=min(ls) if ls else None; t=None
                if F is not None and F<g0+.02:                                   # begun before the border
                    lo=max(L-.04 if L is not None else F-.3,F-.35,pre+.06); hi_=F+.04
                    if hi_-lo>.05: i0,i1=int(round(lo*50)),int(round(hi_*50))+1; x=np.arange(i0,i1)*.02; t=float(x[int(np.argmin(e[i0:i1]+35*np.abs(x-(F-.05))))])      # the quietest place, not far before the letter
                    elif F-.03>pre+.04: t=F-.03
                elif L is not None and L>g0+.11 and (F is None or L<F) and L<nx-.05 and L-g0<.62: t=min(L,F-.03) if F is not None else L
                if t is None: continue
                t=r2(t)
                if abs(t-g0)<.07 or t+.04>=nx or t<=pre+.03 or abs(t-g0)>.9: continue
                if len(J)>2:
                    i=[i for i,x in enumerate(J[2]) if abs(x[0]-w[0])<.03 and x[1]==off]
                    if not i or (J[2][i[0]-1][0]>=t+.02) or i[0]+1<len(J[2]) and J[2][i[0]+1][0]<=t+.04: continue
                    J[2][i[0]][0]=r2(t+.02)
                w[0]=r2(t+.02); E["segs"][a-2][1]=E["segs"][a-1][0]=t; R.bytes(s,a-1,a); n+=1; R.log.append((f"{s}:{a}",g0,"->",t,"letters",X))
    return n
def near(e,t,w=.06):
    i0,i1=max(0,int((t-w)*50)),int((t+w)*50)+1; return (i0+int(np.argmin(e[i0:i1])))*.02
def join(R):
    n=0
    for q_,v in sorted(TB.get("join",{}).get(R.rec,{}).items(),key=lambda x:tuple(map(int,x[0].split(":")))):
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; extra=None
        if isinstance(v,dict): extra=v.get("ev") or [[v["again"],0]]; v=v["at"]
        J=R.group(s,a)
        if J and J[0]<a:                                 # joined already: only the place of the border is to be put right
            if v is None or abs(float(v)-E["segs"][a-1][0])<.03: R.log.append((q_,"is joined already")); continue
            t=r2(float(v)); w=E["w"][a-1]; off=sum(len(E["w"][x-1]) for x in range(J[0],a)); o0=E["segs"][a-1][0]
            if abs(t-o0)>2.6: raise SystemExit(f"far away {R.rec} {q_} {v} {o0}")
            if len(J)>2:
                i=min((abs(x[0]-w[0]),k) for k,x in enumerate(J[2]) if x[1]==off)[1]; J[2][i][0]=r2(t+.02)
                if i and J[2][i-1][0]>=J[2][i][0] or i+1<len(J[2]) and J[2][i+1][0]<=J[2][i][0]: raise SystemExit(f"order of the words {R.rec} {q_} {J[2][max(0,i-1):i+2]}")
            elif E["w"][a-2][-1]>=t or len(w)>1 and w[1]<=t+.02: raise SystemExit(f"order of the words {R.rec} {q_} {E['w'][a-2][-1]} {t} {w[:2]}")
            w[0]=r2(t+.02); E["segs"][a-2][1]=E["segs"][a-1][0]=t; R.bytes(s,a-1,a); n+=1; R.log.append((q_,"border moved",o0,"->",t)); continue
        if not E["segs"][a-1] or not E["segs"][a-2]: continue
        Jp=R.group(s,a-1); p=Jp[0] if Jp else a-1; q=J[1] if J else a
        A_=R.events(s,p,a-1); B_=R.events(s,a,q); off=sum(len(E["w"][x-1]) for x in range(p,a)); t=float(v) if v is not None else E["segs"][a-1][0]
        if abs(t-E["segs"][a-1][0])>2.6: raise SystemExit(f"far away {R.rec} {q_} {v} {E['segs'][a-1]}")
        if A_[-1][0]>t-.03: raise SystemExit(f"last word later than the border {R.rec} {q_} {A_[-2:]} {t}")
        B_=[x for x in B_ if x[1]!=-1]; B_[0][0]=r2(t+.02)
        if extra:                                        # read on, stopped, and begun again: more word starts [time, word]
            B_=B_[:1]+[[r2(x),i] for x,i in extra]+B_[1:]
        if any(y[0]<=x[0] for x,y in zip(B_,B_[1:])): raise SystemExit(f"second word before the first {R.rec} {q_} {B_[:3]}")
        ev=A_+[[x,i+off] for x,i in B_]; E["segs"][a-2][1]=E["segs"][a-1][0]=r2(t); E["w"][a-1][0]=r2(t+.02); R.put(s,p,q,ev); R.bytes(s,a-1,a); n+=1; R.log.append((q_,"joined",[p,q],"border",r2(t)))
    return n
def last(R):
    n=0
    for q_,v in sorted(TB.get("last",{}).get(R.rec,{}).items(),key=lambda x:tuple(map(int,x[0].split(":")))):
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; g=E["segs"][a-1]; pv=E["segs"][a-2] if a>1 else None; w=E["w"][a-1]; v=v if isinstance(v,list) else [v,v]
        if not g: continue
        J=R.group(s,a)
        if J and J[0]<a: raise SystemExit(f"inside a joined group {R.rec} {q_}")
        if abs(v[1]-g[0])>(20 if a==1 else 8 if v[0] is None and v[1]>g[0] else 3): raise SystemExit(f"border by hand far away {R.rec} {q_} {g} {v}")
        old=(pv and pv[1],g[0],w[0]); g[0]=r2(v[1]); f0=w[0]; w0=v[2] if len(v)>2 else None
        if pv and v[0] is not None: pv[1]=r2(v[0])
        if w0 is None: w0=f0 if g[0]+.02<=f0<=g[0]+.45 else g[0]+(.04 if v[0]==v[1] else .1)
        if len(w)>1: w0=min(w0,w[1]-.04)
        w[0]=r2(max(w0,g[0]+.02)); ev=J[2] if J and len(J)>2 else (E["r"][a-1] if not J and E.get("r") and E["r"][a-1] else None)
        if ev:
            for x in ev:
                if x[1]==0: x[0]=w[0]; break
            while len(ev)>1 and ev[0][1]==-1 and ev[0][0]<g[0]: ev[0][0]=r2(g[0]+.01); break
        if a>1: R.bytes(s,a-1,a)
        else: R.bytes(s,a)
        n+=1; R.log.append((q_,"border",old,"->",(pv and pv[1],g[0],w[0])))
    for q_,t in TB.get("end",{}).get(R.rec,{}).items():           # the end of the last ayah of a surah, where he reads on into the next one
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; g=E["segs"][a-1]; J=R.group(s,a); lw=J[2][-1][0] if J and len(J)>2 else E["w"][a-1][-1]
        if a!=NAY[s-1] or abs(t-g[1])>4: raise SystemExit(f"end by hand {R.rec} {q_} {g} {t}")
        if lw>t-.04 and letters((s,a,len(E["w"][a-1])-1)): raise SystemExit(f"last word after the end {R.rec} {q_} {lw} {t}")
        R.log.append((q_,"end",g[1],"->",t)); g[1]=r2(t); R.bytes(s,a); n+=1
    for q_,v in TB.get("events",{}).get(R.rec,{}).items():        # an ayah in which he goes back, word by word by hand: [[time, number of the word from 0], ...]
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; m=len(E["w"][a-1])
        if R.group(s,a) or any(y[0]<=x[0] for x,y in zip(v,v[1:])) or v[0][0]<E["segs"][a-1][0] or v[-1][0]>=E["segs"][a-1][1] or {i for _,i in v}!=set(range(m)): raise SystemExit(f"events by hand {R.rec} {q_}")
        E["w"][a-1]=[next(t for t,i in v if i==g) for g in range(m)]
        if any(y<=x for x,y in zip(E["w"][a-1],E["w"][a-1][1:])): raise SystemExit(f"events by hand: order {R.rec} {q_}")
        R.put(s,a,a,[list(x) for x in v]); R.log.append((q_,"events",len(v))); n+=1
    for q_,v in TB.get("words",{}).get(R.rec,{}).items():         # words whose time was wrong
        s,a=map(int,q_.split(":")); E=R.N[str(s)]; w=E["w"][a-1]
        for i,t in enumerate(v):
            if t is not None: w[i]=t
        if any(y<=x for x,y in zip(w,w[1:])) or w[0]<E["segs"][a-1][0]: raise SystemExit(f"words by hand {R.rec} {q_} {w} {E['segs'][a-1]}")
        R.log.append((q_,"words",v))
    return n
if __name__=="__main__":
    mode=sys.argv[1]
    for rec in sys.argv[2:]:
        R=Rec(rec); n={"split":split,"join":join,"last":last,"trim":trim,"edge":edge,"part":part,"still":still,"noise":noise}[mode](R); print(rec,mode,n,flush=True)
        for x in R.log: print("    ",*x)
        R.save()
