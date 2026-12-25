"""hole.py rec...: he is heard, with syllables, but the listeners wrote nothing and we have no word there: words said twice that we do not know of?"""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=[]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); e0=np.maximum(z["dv"].astype(float),z["db"].astype(float)-4); lt=np.sort(np.concatenate([t for _,t in X.H]+[X.et])); 
        ho=[(a,b) for a,b in zip(lt,lt[1:]) if b-a>1.5]
        for a,b in ho:
            # inside one of our pieces?
            pc=next(((p,q) for p,q in X.inside if p-.1<=a and b<=q+.1),None)
            if not pc: continue
            i0,i1=int((a+.15)*50),int((b-.1)*50); x=e0[i0:i1]; hi=np.percentile(e0[max(0,i0-500):i1+500],80)
            if len(x)<50 or np.mean(x>hi-16)<.7: continue
            # syllables: how often does it sink by 6 dB and rise again?
            n=0; top=x[0]; low=x[0]; up=True
            for v in x:
                if up:
                    top=max(top,v)
                    if v<top-6: up=False; low=v
                else:
                    low=min(low,v)
                    if v>low+6: up=True; top=v; n+=1
            j=int(np.searchsorted(X.et,a+.02))-1
            O.append((n,round(float(b-a),2),X.name(int(X.en[j])),round(float(a),2),round(float(b),2),round(n/(b-a),1)))
    return O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); O.sort(reverse=True); A=[x for x in O if x[0]>=5 and x[5]>=2.2]; json.dump(O,open(f"/tmp/rl/out/ho_{rec}.json","w")); print(rec,"holes",len(O),"with syllables",len(A),A[:8],flush=True)
