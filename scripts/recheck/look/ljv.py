import json,subprocess,re,sys
lim=float(sys.argv[1]); recs=sys.argv[2:]; L=[]
for r in recs:
    O=json.load(open(f"/tmp/rl/out/lj_{r}.json")); L+=[(r,)+tuple(x) for x in O if x[0] is not None and x[0]>lim]
print(len(L))
o=subprocess.run(["python3","/tmp/tm.py"]+[f"{x[0]}/{x[2]}:{x[3]}@{max(0,x[4]-.5):.2f}-{x[4]+max(.6,x[1]+.4):.2f}" for x in L],capture_output=True,text=True).stdout.split("== ")[1:]
for x,y in zip(L,o): print("D",x[1],"group",x[5:7],"first",x[7],"last",x[8],re.sub(r"\s+"," ",y)[:600])
