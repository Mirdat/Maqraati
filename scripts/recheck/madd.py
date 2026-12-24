"""madd.py rec...: ayahs that end with a long vowel before an ayah that begins with a hamza: read on, the vowel is stretched to 4-5 counts; at a stop it has two. How long is it, and how long is it quiet after it?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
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
            g=E["segs"][a-1]; pv=E["segs"][a-2]
            if not g or not pv or abs(g[0]-pv[1])>.5: continue
            pw=QPC[s-1][a-2][-1]; nw=QPC[s-1][a-1][0].replace("۞",""); q=QPC[s-1][a-2]
            i=len(q)-1
            while i>0 and not letters((s,a-1,i)): i-=1
            pw=q[i]; base=[c for c in pw if c in "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهويىٰۥۦٱ"]
            if not base or base[-1] not in "اىويٰۥۦ" or nw[0] not in "أإءآ": continue
            if len(pw)>1 and pw.rstrip()[-1] in "ًٌٍ" : continue
            tan="ً" in pw[-4:] or "ࣰ" in pw[-4:] or "ٗ" in pw[-4:]
            g0=g[0]; J=any(j[0]<a<=j[1] for j in E.get("jn",[])); L=[int(c_) for c_ in letters((s,a-1,i))]; tc=[]
            for h,t in H:
                j0,j1=np.searchsorted(t,g0-3.2),np.searchsorted(t,g0+.25); hh=h[j0:j1]; tt=t[j0:j1]
                for x in range(len(hh)-1,0,-1):
                    if len(L)>1 and hh[x]==L[-1] and hh[x-1]==L[-2]: tc.append(float(tt[x-1])); break
            if not tc: continue
            c=int(g0*50); hi=np.percentile(e[max(0,c-250):c+250],80); i0=int(min(tc)*50); R=e[i0:c+30]; low=np.where(R<hi-9)[0]; low=[x for x in low if x>6]
            # the vowel ends where it is quiet for the first time
            if not low: O.append((9.0,0,s,a,g0,J,tan)); continue
            v=low[0]; r=v
            while r+1<len(R) and R[r+1]<hi-7: r+=1
            O.append((round(v*.02,2),round((r+1-v)*.02,2),s,a,round(g0,2),J,tan,round((i0+v)*.02,2)))
    return ty,O
if __name__=="__main__":
    for rec in sys.argv[1:]:
        ty,O=scan(rec); json.dump(O,open(f"/tmp/rl/out/madd_{rec}.json","w")); P=[x for x in O if not x[6]]; S=[x[0] for x in P if not x[5]]; J=[x[0] for x in P if x[5]]
        md=float(np.median(S)) if S else 0; print(rec,"typ",ty,"n",len(P),"stops: median vowel",round(md,2),"joined",len(J),"median",round(float(np.median(J)),2) if J else "-","long at a stop",sum(1 for x in P if not x[5] and x[0]>1.45*md and x[1]<.5),flush=True)
