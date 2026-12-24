import sys;sys.path.insert(0,"/tmp/rl")
from make import *
rec=sys.argv[1]; D=data(rec); F=files(D); Nw=json.load(open(f"/tmp/rl/new_{rec}.json"))
for x in sys.argv[2:]:
    s,a=[int(v) for v in x.split(":")]; k=next(k for k,(u,d,ay) in enumerate(F) if (s,a) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); dv=z["dv"].astype(int); o=D[str(s)]["segs"][a-1]; n=Nw[str(s)]["segs"][a-1]
    lo=min(o[0],n[0])-1.2; hi=max(o[0],n[0])+1.5; i0,i1=int(lo*50),int(hi*50); m=dv[max(0,i0):i1].max(); print(f"{rec} {s}:{a} old start {o[0]} new start {n[0]}"); print("   "," ".join(f"{(i*.02):.1f}:{dv[i:i+5].max()-m}" for i in range(max(0,i0),i1,5)))
