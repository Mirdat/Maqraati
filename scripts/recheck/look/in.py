"""in.py [-r2] rec/s:a[@from-to] ...: loudness every .04 s with the letters of both listeners put in at their time (a, then b in brackets if it differs), | = the cut before the ayah"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
ND=os.environ.get("ND","/tmp/rl"); STEP=int(os.environ.get("STEP","2")); BEF=float(os.environ.get("BEF","1.0")); AFT=float(os.environ.get("AFT",".9")); C={}
Q_=json.load(open("/home/claude/maqraati/quran.json"))["t"]
QT=lambda s,a:Q_[s-1][a-1].split()
for q in sys.argv[1:]:
    rec,x=q.split("/"); x=x.split("@"); s,a=map(int,x[0].split(":"))
    if rec not in C: C[rec]=(json.load(open(f"{ND}/new_{rec}.json")),files(data(rec)),{})
    N,F,Z=C[rec]; g=N[str(s)]["segs"][a-1]; k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay)
    if k not in Z: Z[k]=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz")
    z=Z[k]; L=np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4); t0,t1=(float(x[1].split("-")[0]),float(x[1].split("-")[1])) if len(x)>1 else (g[0]-BEF,g[0]+AFT)
    i0,i1=int(t0*50),int(t1*50); ev=[]
    for n in "ab":
        t=z[n+"t"]; m=(t>=i0)&(t<i1); ev.append([(int(p),V[v]) for p,v in zip(t[m],z[n+"k"][m]) if RED[v]])
    B=list(ev[1]); out=[]
    for j in range(i0,i1,STEP):
        if j<=round(g[0]*50)<j+STEP: out.append("‖")
        for p,c in ev[0]:
            if j<=p<j+STEP:
                y=next((b for b in B if b[1]==c and abs(b[0]-p)<=6),None)
                if y: B.remove(y); out.append(c)
                else: out.append(c+"ᵃ")
        for b in list(B):
            if j<=b[0]<j+STEP and not any(b[1]==c and abs(b[0]-p)<=6 for p,c in ev[0]): B.remove(b); out.append(c_:=b[1]+"ᵇ")
        out.append(str(int(L[j:j+STEP].mean())))
    pw=" ".join(QT(s,a-1)[-2:]) if a>1 else ""; nw=" ".join(QT(s,a)[:3])
    print(f"== {q} cut {g[0]} [{t0:.2f}] {pw} // {nw}\n   "+" ".join(out))
