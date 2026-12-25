"""late.py rec...: how far is the first letter of a word from the time we give for the word? (the highlight against the voice)"""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=[]; D=[]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        # pieces of the event list of about 60 words, laid on the letters
        ev=X.ev; i=0
        while i<len(ev):
            j=min(len(ev),i+60)
            while j<len(ev) and ev[j][1]!=ev[j-1][1]+1: j+=1
            seg=ev[i:j]; t0=seg[0][0]-.3; t1=(ev[j][0] if j<len(ev) else seg[-1][0]+3); T=np.concatenate([X.LT[w] for _,w in seg]) if seg else np.zeros(0,np.uint8); own=np.concatenate([np.full(len(X.LT[w]),z) for z,(_,w) in enumerate(seg)]) if len(T) else np.zeros(0,int); off=np.concatenate([np.arange(len(X.LT[w])) for _,w in seg]) if len(T) else own
            R=[{} for _ in X.H]
            for n,(h,t) in enumerate(X.H):
                m=(t>=t0)&(t<t1+.15); q=h[m]; tt=t[m]
                if len(q)<4 or not len(T): continue
                s,at=path(q,T)
                for z,p in enumerate(at):
                    if p>=0 and off[p]<=1 and int(own[p]) not in R[n]: R[n][int(own[p])]=float(tt[z])-.1*int(off[p])
            for z,(t,w) in enumerate(seg):
                v=[r[z] for r in R if z in r]
                if not v: continue
                x=min((y-t for y in v),key=abs); D.append(x)
                if len(v)==2 and (min(v)-t>1.0 or max(v)-t<-.4): O.append((round(x,2),X.name(w),t,[round(y,2) for y in v],k))
            i=j
    return O,np.array(D or [0])
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O,D=scan(rec); json.dump(O,open(f"/tmp/rl/out/la_{rec}.json","w")); h=[round(float(np.mean((D>=a)&(D<b)))*100,2) for a,b in ((-99,-.4),(-.4,-.1),(-.1,.3),(.3,.6),(.6,1),(1,99))]
        print(rec,"words",len(D),"% of first letters after our time: <-.4, -.4..-.1, -.1...3, .3-.6, .6-1, >1:",h,"| both listeners far off",len(O),"early",sum(x[0]>0 for x in O),"late",sum(x[0]<0 for x in O),flush=True)
