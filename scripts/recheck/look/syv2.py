import json,subprocess,re,sys,random
sys.path.insert(0,"/tmp/rl")
from make import ST
hows=sys.argv[1].split(","); n=int(sys.argv[2]); recs=sys.argv[3:]; L=[]; random.seed(int(__import__("os").environ.get("SEED","3")))
for r in recs:
    for h in hows:
        O=[x for x in json.load(open(f"/tmp/rl/out/sy_{r}.json")) if len(x)>4 and x[5]==h]; L+=[(r,x) for x in random.sample(O,min(n,len(O)))]
def wd(nm):
    s,a=nm.split(":"); a,i=a.split("."); w=[v for v in ST._U[int(s)-1][int(a)-1].split() if any(map(ST._B,v))]; i=int(i)-1; return (w[i-1] if i else "—")+" ‖ "+w[i]
o=subprocess.run(["python3","/tmp/tm.py"]+[f"{r}/{x[0].split('.')[0]}@{max(0,min([x[1],x[3]]+x[6])-.5):.2f}-{max([x[3]]+x[7])+.3:.2f}" for r,x in L],capture_output=True,text=True).stdout.split("== ")[1:]
for (r,x),y in zip(L,o): print(r,x[0],wd(x[0]),"| ours",x[1],"->",x[3],"d",x[4],"HOW",x[5],"end of the one before",x[6],"first",x[7],x[8],"\n     ",re.sub(r"\s+"," ",y.split("\n",1)[1])[:int(__import__("os").environ.get("W","620"))])
