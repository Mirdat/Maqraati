"""sides.py rec...: at every silence inside our pieces: do the last word before it and the first one after it stand on the right side? The letters of each breath against its words, with one word more or less at either end."""
import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]; nb=0
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty,.4); t0=0.; B=[]
        for a,b in S+[(len(X.e)*.02,len(X.e)*.02)]:
            if a-t0>.4: B.append((t0,a))
            t0=b
        for b0,b1 in B:
            i0,i1=int(np.searchsorted(X.et,b0-.3)),int(np.searchsorted(X.et,b1-.02))
            if i1<=i0: continue
            if not any(a-.6<=b0 and b1<=b+.6 for a,b in X.inside) and not any(a-.6<=b0<b or a<b1<=b+.6 for a,b in X.inside): continue
            mine=[int(x) for x in X.en[i0:i1]]; nb+=1; Q=[h[(t>=b0-.05)&(t<b1+.25)] for h,t in X.H]
            if any(len(q)<4 for q in Q): continue
            T=lambda ws:np.concatenate([X.LT[w] for w in ws]) if ws else np.zeros(0,np.uint8)
            var={"as it is":mine}
            if len(mine)>1: var["last word not said here"]=mine[:-1]; var["first word not said here"]=mine[1:]
            if mine[-1]+1<len(X.LT): var["one word more at the end"]=mine+[mine[-1]+1]
            if mine[0]>0: var["one word more at the beginning"]=[mine[0]-1]+mine
            sc=[{v:globs(q,T(ws)) for v,ws in var.items()} for q in Q]; best=[max(x,key=x.get) for x in sc]
            if best[0]==best[1]!="as it is":
                g=[x[best[0]]-x["as it is"] for x in sc]
                if best[0]=="one word more at the beginning" and i0 and X.en[i0-1]==mine[0]-1 and X.et[i0-1]>b0-1.6 and not any(y-x>=.4 and y<b0-.05 and x>X.et[i0-1] for x,y in S): continue        # the word goes through the quiet place (a soft s, a closed t)
                if best[0]=="last word not said here" and any(abs(x-b1)<.02 and y-x<1.0 for x,y in S) and X.et[i1-1]>b1-.7: continue
                if min(g)>=1.2 and sum(g)>=3.5 and max(x[best[0]]/len(q) for x,q in zip(sc,Q))>.4: O.append((best[0],round(sum(g),1),k,round(b0,2),round(b1,2),X.name(mine[0]),X.name(mine[-1]),float(X.et[i0]),float(X.et[i1-1]),[round(x[best[0]]/len(q),2) for x,q in zip(sc,Q)]))
    return O,nb
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O,nb=scan(rec); json.dump(O,open(f"/tmp/rl/out/sd_{rec}.json","w")); print(rec,"breaths",nb,dict(collections.Counter(x[0] for x in O)),flush=True)
        for x in sorted(O,key=lambda x:-x[1])[:int(os.environ.get("SHOW","0"))]: print("    ",*x)
