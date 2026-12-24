import json,sys,subprocess,re
L=[]; n={}
for r in sys.argv[1:]:
    T=json.load(open("/tmp/rl/mend.json")); T=set(T["last"].get(r,{}))|set(T["join"].get(r,{}))
    for s,a,g0,kd,vl,gl,med,dep,sl,J in json.load(open(f"/tmp/rl/out/hum_{r}.json")):
        if J or f"{s}:{a}" in T or not (vl<.24 and dep<.8): continue
        L.append((kd,vl,gl,med,dep,sl,f"{r}/{s}:{a}@{g0-.75:.2f}-{g0+.55:.2f}")); n[r]=n.get(r,0)+1
print(n,len(L)); out=[]
for i in range(0,len(L),60): out+=subprocess.run(["python3","/tmp/in.py"]+[l[6] for l in L[i:i+60]],capture_output=True,text=True).stdout.split("== ")[1:]
for l,o in zip(L,out):
    o=o.replace("\n  "," ").strip(); o=re.sub(r"@[0-9.-]* cut"," c",o); o=re.sub(r"  +"," ",o)
    print(*l[:6],"|",o[:280])
