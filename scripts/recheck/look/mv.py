import json,sys,subprocess,re,os
g0_,g1_,t1=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]); T0=json.load(open("/tmp/rl/mend.json")); L=[]; n={}
for r in sys.argv[4:]:
    T=set(T0["last"].get(r,{}))|set(T0["join"].get(r,{}))
    for tm,G,s,a,g,l,q,mid,fl,hi,J in json.load(open(f"/tmp/rl/out/mid_{r}.json")):
        if J or f"{s}:{a}" in T or tm>t1 or not g0_<=G<g1_: continue
        if os.environ.get('TOUCH') and not (l<=g+.08 and q>=g-.06): continue
        L.append((tm,G,round(mid),round(fl),round(hi),round(l,2),round(q,2),f"{r}/{s}:{a}@{g-.7:.2f}-{g+.62:.2f}")); n[r]=n.get(r,0)+1
print(n,len(L)); out=[]
for i in range(0,len(L),60): out+=subprocess.run(["python3","/tmp/in.py"]+[l[7] for l in L[i:i+60]],capture_output=True,text=True).stdout.split("== ")[1:]
for l,o in zip(L,out):
    o=o.replace("\n  "," ").strip(); o=re.sub(r"@[0-9.-]* cut"," c",o); o=re.sub(r"  +"," ",o); o=re.sub(r" \[[0-9.]*\]","",o)
    print(l[0],l[1],f"m{l[2]} f{l[3]} h{l[4]} {l[5]}-{l[6]}","|",o[:235])
