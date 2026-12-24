"""first ayahs that are played with the basmala (or the end of the surah before): is there really no stop between?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    D=data(rec);F=files(D);N=json.load(open(f"/tmp/rl/new_{rec}.json"));R=[];ty=json.load(open(RF)).get(rec,{}).get("typ",16.0)
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
        for s,a in ay:
            if a!=1: continue
            E=N[str(s)]; g=E["segs"][0]; w=E["w"][0]
            if not g or not w or w[0]-g[0]<.9: continue
            i0,i1=int((g[0]+.5)*50),int((w[0]+.05)*50); v=e[i0:i1]
            if len(v)<20: continue
            hi=np.percentile(e[max(0,i0-50):i1+200],80); q=np.convolve(v,np.ones(12)/12,"valid"); j=int(np.argmin(q)); 
            if hi-q[j]>=.6*min(ty,30): R.append((s,"from",g[0],"w0",w[0],"quiet at",round((i0+j+6)*.02,2),"dB",int(hi-q[j]),"typ",ty,"events" if (E.get("r") or [0])[0] else ""))
    if R: print(rec,len(R),*R[:20],sep="\n    ",flush=True)
