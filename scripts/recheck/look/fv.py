import json,sys,subprocess,re,os
fr=float(sys.argv[1]); mx=float(os.environ.get("MX","99")); L=[]; n={}; seen=set(open("/tmp/fseen.txt").read().split()) if os.path.exists("/tmp/fseen.txt") else set(); RF=json.load(open("/tmp/rl/refuge.json")) if os.path.exists("/tmp/rl/refuge.json") else {}
for r in sys.argv[2:]:
    T=json.load(open("/tmp/rl/mend.json")); T=set(T["last"].get(r,{}))|set(T["join"].get(r,{}))
    ty=json.load(open("/tmp/rl/typ.json")).get(r,18) if os.path.exists("/tmp/rl/typ.json") else 18
    for x in json.load(open(f"/tmp/rl/out/floor_{r}.json")):
        d,d1,d2,s,a,g0,lo,gap,sl,hi,med,J,k=x
        if J or f"{s}:{a}" in T or d<max(4.5 if ty<20 else 5,fr*ty) or d>mx or f"{r}/{s}:{a}" in seen: continue
        L.append((d,d1,d2,gap,sl,f"{r}/{s}:{a}@{g0-.75:.2f}-{g0+.55:.2f}")); n[r]=n.get(r,0)+1
print(n,len(L))
if os.environ.get("COUNT"): sys.exit()
out=[]
for i in range(0,len(L),60): out+=subprocess.run(["python3","/tmp/in.py"]+[l[5] for l in L[i:i+60]],capture_output=True,text=True).stdout.split("== ")[1:]
f=open("/tmp/fseen.txt","a")
for l,o in zip(L,out):
    o=o.replace("\n  "," ").strip(); o=re.sub(r"@[0-9.-]* cut"," c",o); o=re.sub(r"  +"," ",o); o=re.sub(r" \[[0-9.]*\]","",o)
    print(*l[:5],"|",o[:260]); f.write(l[5].split("@")[0]+"\n")
