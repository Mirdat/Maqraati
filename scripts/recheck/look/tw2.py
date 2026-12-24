import json,sys,subprocess,re,glob,os
only=sys.argv[1:]
L=[]
for f in sorted(glob.glob("/tmp/rl/out/twice_*.json")):
    r=os.path.basename(f)[6:-5]
    if only and r not in only: continue
    D={}
    for x in json.load(open(f)): D.setdefault((x[0],x[1]),x)
    for (s,a),x in D.items(): L.append((r,s,a,x))
for r,s,a,x in L:
    N=json.load(open(f"/tmp/rl/new_{r}.json"))[str(s)]
    R=N.get("r") or [[]]*400
    print("##",r,f"{s}:{a}","cut",x[2],"joined",x[3],x[4],"| before",N["segs"][a-2],"last words",N["w"][a-2][-3:],"rep" if R[a-2] else "","| this",N["segs"][a-1],"w",N["w"][a-1][:3],"rep" if R[a-1] else "")
    o=subprocess.run(["python3","/tmp/lv.py",f"{r}/{s}:{a}@{x[3]-1.2:.2f}-{x[2]+1.8:.2f}"],capture_output=True,text=True).stdout.split("\n")
    print("\n".join(l[:900] for l in o[1:3]))
