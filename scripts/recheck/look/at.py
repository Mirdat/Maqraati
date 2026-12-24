import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import subprocess,re
L={"sudais":["37:26","2:220","37:89","69:45","17:51","74:39","51:11","40:34","20:83","80:16","83:26","94:6","56:37","73:3","86:16","56:32","88:15","12:12"],
"ayyub":["3:4","37:109","37:112","37:48","20:74","20:76","25:52","51:21","51:58","88:9","88:16","94:8","51:48","51:32","51:57","51:60","20:79","51:42","51:56","41:39","23:5","32:19","3:64","102:4","79:9"],
"khalid_ghamdi":["37:104","28:81","37:155"],"bandar":["2:115"],"bandar_haram":["2:144","3:84","30:54"],"talib":["65:11"],
"maher":["70:21","49:11","5:27","8:61","56:83","24:8","55:48","37:155"],"juhani":["78:20","96:4"],"shuraim":["38:68"],"dosari":["55:51"],"qarafi":["80:6","36:69"]}
hand={"sudais":{"73:3":8.04,"56:32":120.4,"12:12":182.46},"ayyub":{"37:112":537.42},"juhani":{"78:20":79.46}}
OUT={}; args=[]
for r,Q in L.items():
    N=json.load(open(f"/tmp/rl/new_{r}.json")); F=files(data(r)); key={(s,a):k for k,(u,d,ay) in enumerate(F) for s,a in ay}; M={f"{x[3]}:{x[4]}":x for x in json.load(open(f"/tmp/rl/out/floor_{r}.json"))}
    for q in Q:
        s,a=map(int,q.split(":")); z=np.load(f"/tmp/rl/lab2/{r}/{key[(s,a)]}.npz"); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); g=N[str(s)]["segs"][a-1][0]
        if any(j[0]<a<=j[1] for j in N[str(s)].get("jn",[])): print(r,q,"is joined already"); continue
        hi=np.percentile(e[int((g-5)*50):int((g+5)*50)],80); c=int(g*50); j=c-4
        # first go into the gap, then up to the next voice
        lo=min(range(c-4,c+16),key=lambda i:e[i]); j=lo
        while j<lo+30 and not (e[j]>=hi-6 and e[j+1]>=hi-6): j+=1
        foot=min(range(max(lo-2,j-8),j+1),key=lambda i:e[i]); at=hand.get(r,{}).get(q,round(foot*.02,2)); OUT.setdefault(r,{})[q]=at
        args.append((r,q,g,at,f"{r}/{q}@{at-.36:.2f}-{at+.24:.2f}"))
out=[]
for i in range(0,len(args),60): out+=subprocess.run(["python3","/tmp/in.py"]+[x[4] for x in args[i:i+60]],capture_output=True,text=True).stdout.split("== ")[1:]
for x,o in zip(args,out):
    o=o.replace("\n  "," ").strip(); o=re.sub(r"@[0-9.-]* cut"," c",o); o=re.sub(r"  +"," ",o); print("at",x[3],"(+%.2f)"%(x[3]-x[2]),"|",o[:200])
json.dump(OUT,open("/tmp/more_join.json","w"))
