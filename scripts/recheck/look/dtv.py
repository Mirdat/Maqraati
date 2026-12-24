import json,subprocess,re,sys,random
r=sys.argv[1]; lo,hi=float(sys.argv[2]),float(sys.argv[3]); n=int(sys.argv[4]); J=len(sys.argv)>5
O=[x for x in json.load(open(f"/tmp/rl/out/dt_{r}.json")) if x[0] is not None and x[5]==J and lo<=x[0]<hi]; print(len(O)); random.seed(int(5)); L=random.sample(O,min(n,len(O))); L.sort(key=lambda x:(x[1],x[2]))
o=subprocess.run(["python3","/tmp/in.py"]+[f"{r}/{x[1]}:{x[2]}@{x[6][1]-.5:.2f}-{max(x[6][2],x[4])+.5:.2f}" for x in L],capture_output=True,text=True).stdout.split("== ")[1:]
for x,y in zip(L,o):
    y=y.replace("\n  "," ").strip(); y=re.sub(r"@[0-9.-]* cut"," c",y); y=re.sub(r"  +"," ",y); print("dt",x[0],"low",x[7],"hi",x[8],"end",x[3],y[:360])
