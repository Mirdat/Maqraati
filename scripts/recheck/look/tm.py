"""tm.py rec/s:a@t0-t1 ...: like in.py, with the time written every .2 s"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
ND=os.environ.get("ND","/tmp/rl"); C={}
for q in sys.argv[1:]:
    rec,x=q.split("/"); x=x.split("@"); s,a=map(int,x[0].split(":"))
    if rec not in C: C[rec]=(json.load(open(f"{ND}/new_{rec}.json")),files(data(rec)),{})
    N,F,Z=C[rec]; g=N[str(s)]["segs"][a-1]; k=next(i for i,(u,d,ay) in enumerate(F) if (s,a) in ay)
    if k not in Z: Z[k]=np.load(f"/tmp/rl/lab2/{rec}/{k}.npz")
    z=Z[k]; L=np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4); t0,t1=(float(y) for y in x[1].split("-")) if len(x)>1 else (g[0]-1,g[0]+1)
    i0,i1=int(round(max(0,t0)*50)),int(round(t1*50)); i0-=i0%2; ev=[]
    for n in "ab":
        t=z[n+"t"]; m=(t>=i0)&(t<i1); ev.append([(int(p),V[v]) for p,v in zip(t[m],z[n+"k"][m]) if RED[v]])
    B=list(ev[1]); out=[]
    for j in range(i0,min(i1,len(L)),2):
        if j%10==0: out.append(f" ({j*.02:.1f})")
        if g and j<=round(g[0]*50)<j+2: out.append("‖")
        for p,c in ev[0]:
            if j<=p<j+2:
                y=next((b for b in B if b[1]==c and abs(b[0]-p)<=6),None)
                if y: B.remove(y); out.append(c)
                else: out.append(c+"ᵃ")
        for b in list(B):
            if j<=b[0]<j+2 and not any(b[1]==c and abs(b[0]-p)<=6 for p,c in ev[0]): B.remove(b); out.append(b[1]+"ᵇ")
        out.append(str(int(L[j:j+2].mean())))
    print(f"== {q} cut {g and g[0]} w {N[str(s)]['w'][a-1][:3]}\n  "+" ".join(out))
