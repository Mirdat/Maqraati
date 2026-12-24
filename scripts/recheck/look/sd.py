import sys; sys.path.insert(0,"/tmp/rl")
from build import *
import st
for q_ in sys.argv[1:]:
    rec,x=q_.split("/"); s,y=map(int,x.split(":")); load_rule(rec); D=data(rec); F=files(D); k=next(i for i,(u,d,ay) in enumerate(F) if (s,y) in ay); h=Heard(rec,k,F[k][2]); O=occs(h); j=next(j for j,o in enumerate(O) if h.W[o.w][:2]==(s,y)); a,b=O[j-1],O[j]
    q=quiet(h.dv,int(a.te/.02),int(b.t/.02)+1); z=h.dv[int(a.te/.02):int(b.t/.02)+1]<=15; h.why=None; r=stopped(h,a,b,q)
    print(q_,"te",round(a.te,2),"t",round(b.t,2),"value",r,"why",h.why,"digital",int(z.sum()),"hush",hush(h.ds,a.te-.04,b.t+.04,25),"quiet",[round(float(v[0]),1) for v in q],"nxt",b.w==a.w+1,"levels",h.ds[int(a.te*50)-2:int(b.t*50)+3:4].tolist())
    w=h.ds[max(0,int((a.te-.04)*50)-250):int((a.te-.04)*50)+250]; print("    p75,p5,p93",np.percentile(w,[75,5,93]),"p4 far",np.percentile(h.ds[max(0,int(a.te*50)-1500):int(a.te*50)+1500:5],4))
