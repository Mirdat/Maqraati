"""silence at the beginning and at the end of the pieces, and voice that no piece plays: sil.py rec..."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
for rec in sys.argv[1:]:
    load_rule(rec);D=data(rec);F=files(D);N=json.load(open(f"/tmp/rl/new_{rec}.json"));lead=[];tail=[];lost=[];n=0
    for k,(u,d,ay) in enumerate(F):
        f=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(f): continue
        z=np.load(f);db=z["db"].astype(np.int16);dv=np.maximum(z["dv"].astype(np.int16),db-4).astype(float);dv=np.convolve(dv,np.ones(5)/5,"same");P=[]
        for s in sorted({s for s,_ in ay}):
            e=N[str(s)];a=1
            while a<=len(e["segs"]):
                g=e["segs"][a-1]
                if not g or (s,a) not in set(ay): a+=1;continue
                J=next((j for j in e.get("jn",[]) if j[0]==a),None);b=J[1] if J else a;P.append((g[0],e["segs"][b-1][1],s,a,b));a=b+1
        P.sort()
        for q,(x,y,s,a,b) in enumerate(P):
            i,j=int(x*50),min(len(dv),int(y*50));w=dv[max(0,i-300):j+300];hi,lo=np.percentile(w,[75,4]);th=lo+.35*(hi-lo);m=dv[i:j]>=th;n+=1
            if m.sum()<5: lead.append((round(y-x,1),s,a,"no voice"));continue
            r=np.nonzero(np.convolve(m,np.ones(5),"valid")>=5)[0]
            if len(r)==0: continue
            if r[0]*.02>.75: lead.append((round(r[0]*.02,1),s,a))
            if (j-i-r[-1]-5)*.02>2.3: tail.append((round((j-i-r[-1]-5)*.02,1),s,b))
            if q+1<len(P):
                x2=P[q+1][0]
                if x2-y>.3:
                    m2=dv[int(y*50):int(x2*50)]>=lo+.6*(hi-lo)
                    if m2.sum()*.02>.8: lost.append((round(m2.sum()*.02,1),s,b,P[q+1][2:4]))
    print(rec,"pieces",n,"| silence before the voice > .75 s:",len(lead),sorted(lead,key=lambda v:-v[0])[:10],"| silence at the end > 2.3 s:",len(tail),sorted(tail,reverse=True)[:6],"| voice between pieces:",len(lost),sorted(lost,key=lambda v:-v[0])[:10],flush=True)
