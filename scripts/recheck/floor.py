"""floor.py rec...: borders called a stop whose lowest level stays clearly above the lowest levels of the stops around it in the same surah (a hum, a closed consonant: he reads on)
every row: d (dB above the neighbours), surah, ayah, cut, lowest level, neighbours, gap s, slope"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
from quiet import match
ND=os.environ.get("ND","/tmp/rl")
def scan(rec):
    N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); ty=json.load(open(RF)).get(rec,{}).get("typ",16.0); O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=np.convolve(np.maximum(z["dv"].astype(float),z["db"].astype(float)-4),np.ones(3)/3,"same"); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((RED[c][m].astype(int),t[m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1: continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]; pw=E["w"][a-2]
            if not g or not w or not pv or not pw or not -.05<g[0]-pv[1]<.6: continue
            if "fs" in E and E["f"][a-1]!=E["f"][a-2]: continue
            J=next((j for j in E.get("jn",[]) if j[0]<a<=j[1]),None); g0=g[0]
            if J and len(J)>2: continue
            f=[int(c_) for q in range(min(3,len(w))) for c_ in letters((s,a,q))][:6]
            A=[x for x in (match(h,t,f,g0-1.2,g0+4,True) for h,t in H) if x]; tf=min(x[0]-.12*x[1] for x in A) if A else g0+.35
            c=int(g0*50); i1=min(int(max(tf,g0+.1)*50)+1,len(e)-3); i0=max(0,c-22); hi=np.percentile(e[max(0,i0-250):i1+250],80)
            sm=np.convolve(e[i0:i1],np.ones(3)/3,"same")[1:-1]; x=i0+1+int(np.argmin(sm)); lo=float(sm.min())
            # the gap around the lowest place: under hi-5
            l=x
            while l>i0-10 and e[l-1]<hi-5: l-=1
            r=x
            while r<i1+15 and e[r+1]<hi-5: r+=1
            q=e[l:r+1]; sl=np.polyfit(np.arange(len(q))*.02,q,1)[0] if len(q)>4 else 0
            O.append([s,a,round(g0,2),round(lo,1),round((r+1-l)*.02,2),round(float(sl),1),round(float(hi),1),round(float(np.median(q)),1),1 if J else 0,k])
    # against the stops around it
    out=[]
    for i,x in enumerate(O):
        nb=[y for y in O[max(0,i-14):i+15] if y is not x and y[9]==x[9] and not y[8]]
        nb=sorted(nb,key=lambda y:abs(y[2]-x[2]))[:9]
        if len(nb)<3: continue
        # both the lowest level and its distance from the voice
        d1=x[3]-float(np.median([y[3] for y in nb])); d2=(x[3]-x[6])-float(np.median([y[3]-y[6] for y in nb]))
        out.append([round(min(d1,d2),1),round(d1,1),round(d2,1)]+x)
    return ty,out
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); O.sort(reverse=True); json.dump(O,open(f"/tmp/rl/out/floor_{rec}.json","w")); S=np.array([x[0] for x in O if not x[11]] or [0]); J=np.array([x[0] for x in O if x[11]] or [0])
        h=lambda X:[int(((X>=a)&(X<b)).sum()) for a,b in ((-99,-2),(-2,0),(0,2),(2,3),(3,4),(4,5),(5,6),(6,8),(8,99))]
        print(rec,"typ",ty,"stops",len(S),h(S),"joined",len(J),h(J),flush=True)
