"""edge2.py rec/s:a[s|e] ...: around the start or the end of the piece"""
import sys,json,subprocess
A=[]
for q in sys.argv[1:]:
    w=q[-1]; r,x=q[:-1].split("/"); s,a=map(int,x.split(":")); E=json.load(open(f"/tmp/rl/new_{r}.json"))[str(s)]; g=E["segs"][a-1]; t=g[0] if w=="s" else g[1]
    nx=E["segs"][a] if w=="e" and a<len(E["segs"]) else None
    print("##",q,g,"next",nx,"words",E["w"][a-1][:2],E["w"][a-1][-2:]); print(subprocess.run(["python3","/tmp/tm.py",f"{r}/{s}:{a}@{max(0,t-(2.6 if w=='e' else 1.6)):.2f}-{t+(1.8 if w=='e' else 2.6):.2f}"],capture_output=True,text=True).stdout.replace("\n","")[:1500])
