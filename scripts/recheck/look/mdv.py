import json,subprocess,re,sys
f=float(sys.argv[1]); 
for r in sys.argv[2:]:
    O=json.load(open(f"/tmp/rl/out/madd_{r}.json")); P=[x for x in O if not x[6]]; S=sorted(x[0] for x in P if not x[5]); md=S[len(S)//2] if S else 0
    L=[x for x in P if not x[5] and x[0]>f*md and x[1]<.5]
    if not L: continue
    o=subprocess.run(["python3","/tmp/in.py"]+[f"{r}/{x[2]}:{x[3]}@{max(0,min(x[4],x[7] if len(x)>7 else x[4])-1.2):.2f}-{x[4]+.7:.2f}" for x in L],capture_output=True,text=True).stdout.split("== ")[1:]
    for x,y in zip(L,o):
        y=y.replace("\n  "," ").strip(); y=re.sub(r"@[0-9.-]* cut"," c",y); y=re.sub(r"  +"," ",y); print("vowel",x[0],"quiet",x[1],"(median",round(md,2),")",y[:420])
