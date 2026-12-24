import json,sys
for q in sys.argv[1:]:
    r,x=q.split("/"); s,a=map(int,x.split(":")); N=json.load(open(f"/tmp/rl/new_{r}.json")); E=N[str(s)]; J=next((j for j in E.get("jn",[]) if j[0]<=a<=j[1]),None)
    if not J: print(q,"not joined",E["segs"][a-1]); continue
    p,z=J[0],J[1]; cnt=[len(E["w"][x-1]) for x in range(p,z+1)]; nm=[f"{x}.{i+1}" for x in range(p,z+1) for i in range(cnt[x-p])]
    ev=J[2] if len(J)>2 else [[t,n] for n,t in enumerate(t for x in range(p,z+1) for t in E["w"][x-1])]
    print(q,"group",p,z,"segs",[E["segs"][x-1] for x in range(p,z+1)]); print("   "," ".join(("*" if i and n!=ev[i-1][1]+1 else "")+f"{nm[n] if n>=0 else '-'}@{t}" for i,(t,n) in enumerate(ev))[:1800])
