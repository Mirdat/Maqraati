"""doubt.py rec...: the doubtful beginnings and ends that the listening of the pieces found, beside what was heard in the whole recording there"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
SKIP={(5,32)}
for rec in sys.argv[1:]:
    L=json.load(open(f"/tmp/rl/out/pieces_{rec}.json")); N=json.load(open(os.environ.get("ND","/tmp/rl")+f"/new_{rec}.json")); F=files(data(rec)); Z={}
    ok_n=0; out_=[]
    for l in L:
        if l[1] not in ("first","last"): continue
        s,a,b=int(l[2]),int(l[3]),int(l[4]); x,y=float(l[5]),float(l[6])
        if (s,a) in SKIP or l[1]=="first" and a==1: continue
        k=next((i for i,(u,d,ay) in enumerate(F) if (s,a if l[1]=="first" else b) in ay),None)
        if k is None: continue
        if k not in Z: Z[k]=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz")
        z=Z[k]; e=np.maximum(z["dv"].astype(int),z["db"].astype(int)-4); t0,t1=(x-.9,x+1.5) if l[1]=="first" else (y-2.0,y+.7); q=x if l[1]=="first" else y; H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; H.append("".join(V[v] for v in c[(t>=t0)&(t<q)])+" | "+"".join(V[v] for v in c[(t>=q)&(t<t1)]))
        if l[1]=="first":                                       # is the beginning of the ayah there in the whole recording, just after the cut?
            W1=[c_ for i_ in range(3) for c_ in (letters((s,a,i_)) if i_<len(WORDS[s-1][a-1]) else [])][:3]; fine=False
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; h=[int(RED[v]) for v in c[(t>=x-.02)&(t<x+2.6)] if RED[v]][:6]
                fine|=any(h[i:i+len(W1)]==W1 for i in range(4))
            if fine: ok_n+=1; continue
        else:
            W1=[c_ for i_ in range(max(0,len(WORDS[s-1][b-1])-3),len(WORDS[s-1][b-1])) for c_ in letters((s,b,i_))][-3:]; fine=False
            for n in "ab":
                t=z[n+"t"]*.02; c=z[n+"k"]; h=[int(RED[v]) for v in c[(t>=y-6)&(t<y+.05)] if RED[v]][-6:]
                fine|=any(h[i:i+len(W1)]==W1 for i in range(len(h)))
            if fine: ok_n+=1; continue
        wd="".join(V[c_] for i_ in range(2) for c_ in (letters((s,a,i_)) if i_<len(WORDS[s-1][a-1]) else [])) if l[1]=="first" else "".join(V[c_] for i_ in range(max(0,len(WORDS[s-1][b-1])-2),len(WORDS[s-1][b-1])) for c_ in letters((s,b,i_)))
        lv=" ".join(str(int(e[j:j+5].mean())) for j in range(max(0,int((q-.5)*50)),int(q*50),5))+" | "+" ".join(str(int(e[j:j+5].mean())) for j in range(int(q*50),min(len(e),int((q+.8)*50)),5))
        out_.append(f" {l[1]} {s}:{a}{'-'+str(b) if b!=a else ''} @{q} {l[0]} text {wd} piece {l[7]} whole A {H[0]} B {H[1]} level {lv}")
    print("==",rec,"doubtful, but there in the whole recording:",ok_n,"| to look at:",len(out_)); print(*out_,sep="\n") if out_ else None
