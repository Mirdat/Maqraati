import json,sys
sys.path.insert(0,"/tmp/rl")
from breaths import *
lim=float(sys.argv[1]); tot=0; ALL={}
for r in sys.argv[2:]:
    O=json.load(open(f"/tmp/rl/out/la_{r}.json")); N=json.load(open(f"/tmp/rl/new_{r}.json")); F=files(data(r)); L=[]
    ks={x[4] for x in O if x[0]>=lim}; X={}
    for x in sorted(O,key=lambda x:(x[4],x[2])):
        if x[0]<lim: continue
        k=x[4]
        if k not in X: X[k]=File(r,k,F,N)
        f=X[k]; s,a=x[1].split(":"); a,i=a.split("."); q=(int(s),int(a),int(i)-1); w=f.wi[(q[0],q[1])]+q[2]; kd=kind(q)
        if kd in ("an","n","m","inn") and x[0]<2.2: continue
        t=x[2]; y=min(x[3]); again=any(abs(tt-y)<1.2 and n==w and abs(tt-t)>.3 for tt,n in f.ev)          # said again there
        nxt=[(tt,n) for tt,n in f.ev if t<tt<y]
        if again or len(nxt)>=2: continue
        i0,i1=int((t+.2)*50),int((y-.15)*50); lev=f.e[i0:i1]; hi=np.percentile(f.e[max(0,i0-500):i1+500],80)
        if not len(lev): continue
        loud=float(np.mean(lev>hi-16)); L.append((x[0],x[1],t,y,kd,round(loud,2),f.name(w-1) if w else "",[(tt,f.name(n)) for tt,n in nxt]))
    ALL[r]=L; tot+=len(L)
    if L: print("==",r,len(L)); [print("   ",*z) for z in sorted(L,reverse=True)[:int(__import__('os').environ.get('TOP','6'))]]
print(tot); json.dump(ALL,open("/tmp/laf.json","w"),default=str)
