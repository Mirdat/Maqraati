"""ltr.py rec/s:a@t0-t1: only the letters of both listeners (with times every ~2 s) and the level per half second"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import re
VOC=None
for q in sys.argv[1:]:
    m=re.match(r"(\w+)/(\d+):(\d+)@([\d.]+)-([\d.]+)",q); r,s,a,t0,t1=m[1],int(m[2]),int(m[3]),float(m[4]),float(m[5])
    F=files(data(r)); k=next(k for k,(u,d,ay) in enumerate(F) if (s,a) in [tuple(x) for x in ay]); z=np.load(f"/tmp/rl/lab2/{r}/{k}.npz"); e=np.maximum(z["dv"].astype(float),z["db"].astype(float)-4)
    print("==",q)
    print("  level/.5s:"," ".join(str(int(np.percentile(e[int(t*50):int(t*50)+25],70))) for t in np.arange(t0,t1,.5)))
    for n in "ab":
        t=z[n+"t"]*.02; c=z[n+"k"]; o="";last=-9
        for x,y in zip(c,t):
            if t0<=y<=t1:
                if y-last>1.2: o+=f" [{y:.1f}]"
                o+=(V[int(x)] if RED[int(x)] else ""); last=y
        print("  ",n,o)
