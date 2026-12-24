import json,subprocess,re,sys
rec=sys.argv[1]; O=json.load(open(f"/tmp/tmg_{rec}.json")); lo=float(sys.argv[2]); L=[x for x in O if x[6] and x[0]>=lo]; L.sort(key=lambda x:-x[0]); print(len(L))
o=subprocess.run(["python3","/tmp/in.py"]+[f"{rec}/{x[2]}:{x[3]}@{max(0,x[5]-1.6):.2f}-{x[5]+1.3:.2f}" for x in L],capture_output=True,text=True).stdout.split("== ")[1:]
for x,y in zip(L,o):
    y=y.replace("\n  "," ").strip(); y=re.sub(r"@[0-9.-]* cut"," c",y); y=re.sub(r"  +"," ",y); print("depth",x[0],"hi",x[7],"lo",x[8],y[:420])
