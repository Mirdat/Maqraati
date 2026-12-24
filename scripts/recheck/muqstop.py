"""openings with letters: is there a stop between the beginning of the piece and the first word after the letters, with a voice on both sides? Then the basmala (or a part of it) is still in it. And does the piece begin in the voice?"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def runs(e,i0,i1,hi,lo):
    th=lo+.42*(hi-lo); m=e[i0:i1]>=th; R=[]; i=0
    while i<len(m):
        if not m[i]: i+=1; continue
        j=i
        while j+1<len(m) and (m[j+1] or m[j+2:j+16].any()): j+=1      # a gap of .3 s is none
        if j-i>=12: R.append((i0+i,i0+j+1))
        i=j+1
    return R
T=0
for rec in sys.argv[1:]:
    D=data(rec);F=files(D);N=json.load(open(os.environ.get("PAT","/tmp/rl/new_%s.json")%rec));O=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); e=smooth(np.maximum(z["dv"].astype(np.int16),z["db"].astype(np.int16)-4))
        for s,a in ay:
            if (s,a) not in MUQ: continue
            E=N[str(s)]; g=E["segs"][a-1]; w=E["w"][a-1]
            if not g or not w: O.append((s,a,"none")); continue
            nw=w[1] if len(w)>1 else (E["w"][a][0] if a<len(E["w"]) and E["w"][a] else g[1]); i0=int(g[0]*50); i1=int(nw*50); lv=e[max(0,i0-400):i1+500]; hi=np.percentile(lv,80); lo=max(hi-45,np.percentile(lv,6)); R=runs(e,i0,i1-8,hi,lo)
            before=runs(e,max(0,i0-int(15*50)),i0,hi,lo)
            if len(R)>1 and hi-lo>12: O.append((s,a,"runs",[(round(x*.02,1),round(y*.02,1)) for x,y in R],"w0",w[0],"next",nw))
            elif R and before and before[-1][1]>=i0-4 and hi-lo>12 and e[max(0,i0-3):i0+4].min()>lo+.42*(hi-lo) and a==1 and not (E.get("r") or [None])[0]: O.append((s,a,"begins in the voice",[round(v*.02,1) for v in before[-1]],"piece",g[0],"w0",w[0]))
            elif not R: O.append((s,a,"no voice",g,w[:2]))
    T+=len(O); print(rec,len(O),*O[:14],sep="\n    " if O else " ",flush=True)
print("all",T)
