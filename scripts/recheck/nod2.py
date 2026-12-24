import sys;sys.path.insert(0,"/tmp/rl"); sys.argv=[sys.argv[0]]+sys.argv[1:]
from nod import *
D,N,I=mke.make(rec); print(rec,I["stat"],len(I["new"]),I["LOG"][:8],len(I["left"]))
ds=[];de=[];dw=[];bad=[]
for s,e in D0.items():
    for i,g in enumerate(e["segs"]):
        if not g: continue
        n=N[s]["segs"][i]
        if not n: bad.append((s,i+1,"none")); continue
        ds.append(n[0]-g[0]); de.append(n[1]-g[1]); dw+=[p-q for p,q in zip(N[s]["w"][i],e["w"][i])]
        if abs(n[0]-g[0])>1 or abs(n[1]-g[1])>2: bad.append((s,i+1,g,n))
for n,z in (("start",ds),("end",de),("words",dw)): print(n,np.percentile(z,[1,5,50,95,99]).round(2).tolist())
print(len(bad),[b for b in bad if (int(b[0]),b[1]) in MUQ][:40]); print(len(bad),[b for b in bad if (int(b[0]),b[1]) not in MUQ][:14])
