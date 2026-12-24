import json,subprocess,re,sys
mk={}
try:
    T=json.load(open("/tmp/rl/mend.json"))["last"]
except Exception: T={}
for rec in sys.argv[1:]:
    O=json.load(open(f"/tmp/rl/out/quiet_{rec}.json"))[0]; L=[]
    for x in O:
        s,a,cut=x[1],x[2],x[3]; b0,b1=x[9],x[10]
        if f"{s}:{a}" in T.get(rec,{}): continue
        L.append((s,a,cut,b0,b1))
    if not L: continue
    out=subprocess.run(["python3","/tmp/in.py"]+[f"{rec}/{s}:{a}@{min(c,b0)-.55:.2f}-{max(c,b1)+.65:.2f}" for s,a,c,b0,b1 in L],capture_output=True,text=True).stdout.split("== ")[1:]
    for (s,a,c,b0,b1),o in zip(L,out):
        o=re.sub(r"  +"," ",o.replace("\n  "," ").strip()); o=re.sub(r"@[0-9.-]* cut"," c",o)
        print("better",b0,b1,"|",o[:420])
