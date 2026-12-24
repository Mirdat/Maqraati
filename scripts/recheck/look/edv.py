import re,sys,subprocess,random
n=int(sys.argv[1]); recs=sys.argv[2:]; rec=None; D={}
for l in open("/tmp/m5.txt"):
    m=re.match(r"(\w+) edge",l)
    if m: rec=m[1]; continue
    m=re.match(r"\s+(\d+):(\d+) ([\d.]+) -> ([\d.]+) letters (.*)",l)
    if m: D.setdefault(rec,[]).append((int(m[1]),int(m[2]),float(m[3]),float(m[4]),m[5]))
random.seed(5); L=[]
for r in recs:
    x=D.get(r,[]); x=x if len(x)<=n else sorted(random.sample(x,n)); L+=[(r,)+y for y in x]
o=subprocess.run(["python3","/tmp/tm.py"]+[f"{r}/{s}:{a}@{max(0,min(b,c)-.45):.2f}-{max(b,c)+.5:.2f}" for r,s,a,b,c,_ in L],capture_output=True,text=True).stdout.split("== ")[1:]
for x,y in zip(L,o): print(f"{x[3]} -> {x[4]} {x[5]}",re.sub(r"\s+"," ",y)[:520])
