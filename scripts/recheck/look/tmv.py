import json,subprocess,re,sys,random
rec=sys.argv[1]; O=json.load(open(f"/tmp/tmg_{rec}.json")); lo,hi=float(sys.argv[2]),float(sys.argv[3]); g=sys.argv[4]; n=int(sys.argv[5]); seed=int(sys.argv[6]) if len(sys.argv)>6 else 1
L=[x for x in O if not x[6] and lo<=x[0]<hi and (x[1]>.01)==(g=="gap")]; print(len(L)); random.seed(seed); L=random.sample(L,min(n,len(L))); L.sort(key=lambda x:(x[2],x[3]))
o=subprocess.run(["python3","/tmp/in.py"]+[f"{rec}/{x[2]}:{x[3]}@{max(0,x[4]-1.0):.2f}-{x[5]+.9:.2f}" for x in L],capture_output=True,text=True).stdout.split("== ")[1:]
for x,y in zip(L,o):
    y=y.replace("\n  "," ").strip(); y=re.sub(r"@[0-9.-]* cut"," c",y); y=re.sub(r"  +"," ",y); print("depth",x[0],"gap",x[1],"hi",x[7],"lo",x[8],"end",x[4],y[:int(sys.argv[7]) if len(sys.argv)>7 else 420])
