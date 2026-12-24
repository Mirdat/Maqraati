import json,subprocess,re,sys,numpy as np
sys.path.insert(0,"/tmp/rl")
from make import *
L=[]
for r in sys.argv[1:]:
    N=json.load(open(f"/tmp/rl/new_{r}.json")); F=files(data(r)); key={(s,a):k for k,(u,d,ay) in enumerate(F) for s,a in ay}
    for s in sorted((x for x in N if x.isdigit()),key=int):
        for j in N[s].get("jn",[]):
            for a in range(j[0]+1,j[1]+1): L.append((r,int(s),a,N[s]["segs"][a-1][0],j[:2],key.get((int(s),a))))
print(len(L))
o=subprocess.run(["python3","/tmp/tm.py"]+[f"{r}/{s}:{a}@{max(0,t-1.0):.2f}-{t+.8:.2f}" for r,s,a,t,j,k in L],capture_output=True,text=True).stdout.split("== ")[1:]
for (r,s,a,t,j,k),y in zip(L,o):
    z=np.load(f"/tmp/rl/lab2/{r}/{k}.npz"); d=z["dv"].astype(int); i=int(t*50); x=d[max(0,i-50):i+40]
    print(j,re.sub(r"\s+"," ",y)[:620],"| lowest in the voice band",int(x.min()),"80%",int(np.percentile(d[max(0,i-250):i+250],80)))
