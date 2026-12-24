import json,sys
Q=json.load(open("/home/claude/maqraati/quran.json"))["t"]
for q in sys.argv[1:]:
    r,x=q.split("/"); s,a=x.split(":"); N=json.load(open(f"/tmp/rl/new_{r}.json"))[s]; i=int(a)-1
    print(q,"seg",N["segs"][i],"w",N["w"][i],"r",(N.get("r") or [[]]*400)[i],"jn",[j[:2] for j in N.get("jn",[]) if j[0]<=i+1<=j[1]])
