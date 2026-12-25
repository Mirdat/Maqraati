import sys;sys.path.insert(0,"/tmp/rl")
from breaths import *
for rec in sys.argv[1:]:
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); D=[]; ex=[]
    for k,(u,d,ay) in enumerate(F):
        if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz") or not ay: continue
        X=File(rec,k,F,N)
        if not X.ev: continue
        S=silences(X.e,ty,.4); A=np.array([a for a,_ in S]); 
        if not len(A): continue
        for t,w in X.ev:
            i=int(np.searchsorted(A,t+.0001))-1
            if i>=0 and t<S[i][1]-.03 and any(a<=t<=b for a,b in X.inside[max(0,int(np.searchsorted([x[0] for x in X.inside],t))-2):][:3]): D.append(S[i][1]-t); ex.append((round(S[i][1]-t,2),X.name(w),t,round(S[i][0],2),round(S[i][1],2)))
    D=np.array(D or [0]); ex.sort(reverse=True)
    print(rec,"events inside a silence",len(ex),"earlier than the voice by >.15:",int((D>.15).sum()),">.3:",int((D>.3).sum()),">.5:",int((D>.5).sum()),">.8:",int((D>.8).sum()),ex[:3],flush=True)
