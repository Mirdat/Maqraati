import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import subprocess,re
lim=float(sys.argv[1]); L=[]; n={}; T0=json.load(open("/tmp/rl/mend.json"))["last"]
for r in sys.argv[2:]:
    O,mi=json.load(open(f"/tmp/rl/out/fl_{r}.json")); F=files(data(r)); key={(s,a):k for k,(u,d,ay) in enumerate(F) for s,a in ay}; N=json.load(open(f"/tmp/rl/new_{r}.json")); Z={}
    for D,s,a,g0,A,B,w0 in O:
        if D>=lim: break
        if f"{s}:{a}" in T0.get(r,{}): continue
        k=key[(s,a)]
        if k not in Z: z=np.load(f"/tmp/rl/lab2/{r}/{k}.npz"); Z[k]=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same")
        e=Z[k]; tf=g0+D; i=int(tf*50); hi=np.percentile(e[max(0,i-250):i+250],80); lv=e[max(0,i-12):i+3].max(); ty=T0 and json.load(open("/tmp/rl/typ.json")).get(r,18)
        if lv<hi-max(10,.4*ty): continue
        L.append((D,round(hi-lv),r,f"{r}/{s}:{a}@{g0-.9:.2f}-{g0+.7:.2f}")); n[r]=n.get(r,0)+1
print(n,len(L)); out=[]
for i in range(0,len(L),60): out+=subprocess.run(["python3","/tmp/in.py"]+[l[3] for l in L[i:i+60]],capture_output=True,text=True).stdout.split("== ")[1:]
for l,o in zip(L,out):
    o=o.replace("\n  "," ").strip(); o=re.sub(r"@[0-9.-]* cut"," c",o); o=re.sub(r"  +"," ",o); print(l[0],l[1],"|",o[:300])
