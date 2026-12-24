import json,sys,subprocess,re,os
L=[]
for r in sys.argv[1:]:
    for x in json.load(open(f"/tmp/rl/out/bump2_{r}.json")): L.append(f"{r}/{x[1]}:{x[2]}@{x[4]-.7:.2f}-{x[3]+.7:.2f}")
out=subprocess.run(["python3","/tmp/in.py"]+L,capture_output=True,text=True).stdout.split("== ")[1:]
for o in out: o=o.replace("\n  "," ").strip(); o=re.sub(r"@[0-9.-]* cut"," c",o); o=re.sub(r"  +"," ",o); print(o[:420])
