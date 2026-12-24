"""twice.py rec...: he reads on into the next ayah, stops, and begins it again: the last letters of the ayah before followed directly by the first ones of the ayah are heard well before the cut"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def scan(rec):
    N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw: continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            if any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            g0=g[0]; f=[int(c_) for q in range(min(4,len(w))) for c_ in letters((s,a,q))]; l=[int(c_) for q in range(len(pw)) for c_ in letters((s,a-1,q))]
            for li,(h,t) in enumerate(H):
                for nl,nf in ((2,4),(3,3),(4,2)):
                    pat=l[-nl:]+f[:nf]; i0,i1=np.searchsorted(t,max(pv[0],g0-15)),np.searchsorted(t,g0-.7); x=h[i0:i1]; tt=t[i0:i1]; whole="".join(chr(65+c) for c in l+[0]); 
                    if len(pat)<6: continue
                    if "".join(chr(65+c) for c in pat) in "".join(chr(65+c) for c in l): continue    # the ayah itself has these letters
                    hit=[i for i in range(len(x)-5) if list(x[i:i+6])==pat]
                    for i in hit:
                        if tt[i+nl]-tt[i+nl-1]<.9: O.append((s,a,round(g0,2),round(float(tt[i+nl-1]),2),round(float(tt[i+nl]),2),"ab"[li]))
    return sorted(set(O))
if __name__=="__main__":
    for rec in sys.argv[1:]:
        O=scan(rec); json.dump(O,open(f"/tmp/rl/out/twice_{rec}.json","w")); D={}
        for x in O: D.setdefault((x[0],x[1]),[]).append(x)
        print(rec,len(D),[f"{s}:{a} cut {v[0][2]} joined at {v[0][3]}-{v[0][4]} {''.join(sorted(set(x[5] for x in v)))}" for (s,a),v in D.items()],flush=True)
