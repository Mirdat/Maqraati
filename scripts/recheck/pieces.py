"""python3 pieces.py make <rec>...   -> /tmp/rl/pieces.json: every piece of the new data, in stretches of at most 30 s cut in pauses
   python3 pieces.py look <rec>...   -> what was heard in them (lab-<rec>-*-pieces) against the text"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
MAX=30.0
def load(rec): p=os.environ.get("ND","/tmp/rl")+f"/new_{rec}.json"; return json.load(open(p))
def units(N):
    """[(surah, first ayah, last ayah, from, to, file, events [[t, (ayah, word)]])]"""
    out=[]
    for s in range(1,115):
        e=N.get(str(s)); a=1
        if not e: continue
        while a<=NAY[s-1]:
            g=e["segs"][a-1]
            if not g: a+=1; continue
            J=next((j for j in e.get("jn",[]) if j[0]==a),None); b=J[1] if J else a; f=e["fs"][e["f"][a-1]] if "fs" in e else e
            if J and len(J)>2:
                W_=[(x,i) for x in range(a,b+1) for i in range(len(WORDS[s-1][x-1]))]; ev=[[t,W_[w] if w>=0 else None] for t,w in J[2]]
            elif J: ev=[[t,(x,i)] for x in range(a,b+1) for i,t in enumerate(e["w"][x-1])]
            else: ev=[[t,(a,i) if i>=0 else None] for t,i in evs(e,a)]
            out.append((s,a,b,g[0],e["segs"][b-1][1],f["u"],ev)); a=b+1
    return out
def stretches(rec,N):
    D=data(rec); key={u:k for k,(u,_,_) in enumerate(files(D))}; Q=collections.defaultdict(list); M=collections.defaultdict(list); cuts={}
    for n,(s,a,b,x,y,u,ev) in enumerate(units(N)):
        if y-x<=MAX: Q[u].append([x,y]); M[u].append((n,0)); continue
        if u not in cuts:
            f=f"/tmp/rl/lab2/{rec}/{key[u]}.npz"; cuts[u]=np.load(f)["cut"]*.02 if os.path.exists(f) else np.zeros(0)
        c=[v for v in cuts[u] if x+2<v<y-2]; p=x; j=0
        while y-p>MAX:
            q=[v for v in c if p+6<v<=p+MAX]; v=float(q[-1]) if q else p+MAX-2
            Q[u].append([round(p,2),round(v,2)]); M[u].append((n,j)); j+=1; p=v
        Q[u].append([round(p,2),y]); M[u].append((n,j))
    return Q,M
def align(R,H):
    """letters of the text that were heard (edit distance over the kinds of sound): for each letter of the text True or False, and how many extra letters"""
    n,m=len(R),len(H); C=np.zeros((n+1,m+1),np.int32); C[:,0]=3*np.arange(n+1); C[0,:]=3*np.arange(m+1)
    S=SUB[np.ix_(R,H)].astype(np.int32) if n and m else np.zeros((n,m),np.int32)
    for i in range(1,n+1):
        d=C[i-1,:-1]+S[i-1]; up=C[i-1,1:]+3; best=np.minimum(d,up); row=C[i]; prev=row[0]
        for j in range(1,m+1): prev=min(int(best[j-1]),prev+3); row[j]=prev
    ok=[False]*n; i,j=n,m; ins=0
    while i and j:
        if C[i,j]==C[i-1,j-1]+S[i-1,j-1]: ok[i-1]=bool(S[i-1,j-1]==0); i-=1;j-=1
        elif C[i,j]==C[i-1,j]+3: i-=1
        else: j-=1; ins+=1
    return ok,ins+j
if __name__=="__main__":
    if sys.argv[1]=="make":
        A={}
        for rec in sys.argv[2:]: Q,M=stretches(rec,load(rec)); A[rec]=Q; print(rec,"stretches",sum(len(v) for v in Q.values()),round(sum(b-a for v in Q.values() for a,b in v)/3600,1),"h")
        json.dump(A,open("/tmp/rl/pieces.json","w"),separators=(",",":"))
    else:
        for rec in sys.argv[2:]:
            N=load(rec); UN=units(N); Q,M=stretches(rec,N); H={}
            import glob
            for f in glob.glob(f"/tmp/rl/lab2/{rec}/pieces*.json"): H.update(json.load(open(f)))
            got=collections.defaultdict(dict)
            for u,v in H.items():
                if len(v)!=len(M.get(u,[])): print("  other cuts than now",rec,u[-30:],len(v),len(M.get(u,[]))); continue
                for (n,j),x in zip(M[u],v): got[n][j]=x
            c=collections.Counter(); L=[]
            for n,(s,a,b,x,y,u,ev) in enumerate(UN):
                if n not in got: c["not heard"]+=1; continue
                h=[k for j in sorted(got[n]) for t,k in got[n][j]]; h=np.array([v for v in RED[np.array(h,int)] if v],int) if h else np.zeros(0,int)
                wl=[]; R=[]
                for t,q in ev:
                    if q is None: continue
                    if q[1]==0 and (s,q[0]) in MUQ: r=[]
                    else: r=reduce_word(WORDS[s-1][q[0]-1][q[1]])
                    wl.append((q,len(R),len(R)+len(r))); R+=r
                if len(R)>1500 or not R: c["skipped"]+=1; continue
                ok,ins=align(np.array(R,int),h); c["pieces"]+=1; c["letters"]+=len(R); c["right"]+=sum(ok); c["extra"]+=ins; W2=[w for w in wl if w[2]>w[1]]
                f,l=W2[0],W2[-1]; mus=(s,a) in MUQ
                sc=lambda w:sum(ok[w[1]:w[2]])/(w[2]-w[1]); first=1.0 if mus else sc(f); last=sc(l); bad=[w[0] for w in W2[1:-1] if sc(w)<.34]
                # the word at the edge by itself: is it in the first (last) letters heard? (a passage that is read twice is written only once in a long stretch)
                near=lambda w,H_: 1-ldist([int(v) for v in H_],R[w[1]:w[2]])/(w[2]-w[1])
                if first<.6 and not mus: first=max(first,near(f,h[:(f[2]-f[1])*2+4]))
                if last<.6: last=max(last,near(l,h[-((l[2]-l[1])*2+4):]))
                if first<.6: c["first word doubtful"]+=1; L.append((round(first,2),"first",s,a,b,x,y,"".join(V[k] for t,k in got[n][0][:14])))
                if last<.6: c["last word doubtful"]+=1; L.append((round(last,2),"last",s,a,b,x,y,"".join(V[k] for t,k in got[n][max(got[n])][-14:])))
                if bad: c["words inside not heard"]+=len(bad); c["pieces with that"]+=1; L.append((1,"inside",s,a,b,x,y,bad[:8]))
                if ins>6: c["pieces with more than the text"]+=1; L.append((1,"extra",s,a,b,x,y,ins))
            print(rec,dict(c),"right",round(100*c["right"]/max(1,c["letters"]),2),"%"); json.dump([list(map(str,l)) for l in L],open(f"/tmp/rl/out/pieces_{rec}.json","w"),ensure_ascii=False)
            for kind in ("first","last","inside","extra"):
                for l in sorted([l for l in L if l[1]==kind],key=lambda l:l[0])[:int(os.environ.get("SHOW","8"))]: print("     ",*l)
