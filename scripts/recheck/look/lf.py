"""lf.py rec/s@t0-t1: loudness every .04 s"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for q in sys.argv[1:]:
    rec,x=q.split("/"); s,t=x.split("@"); s=int(s.split(":")[0]); a=int(x.split("@")[0].split(":")[1]) if ":" in x else 1; t0,t1=map(float,t.split("-")); F=files(data(rec)); k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay); z=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz"); L=np.maximum(z["dv"].astype(int),z["db"].astype(int)-4)
    print(q," ".join(f"{j*.02:.2f}:{L[j]}" for j in range(int(t0*50),int(t1*50),2)))
