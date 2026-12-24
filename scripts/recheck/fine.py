"""How close can word times be that come from the letters alone? Compared with the present (finer) ones, where the order of reading is the same."""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
SH=ID["ّ"]; NM={ID["ن"],ID["م"]}; LAM=ID["ل"]; WASL={ID["ٱ"],ID["ا"]}
def nasal(q):
    """does the word begin with a long nasal sound (a doubled n or m, also after al-)?"""
    s,a,i=q; w=BAS[i] if a==0 else WORDS[s-1][a-1][i]; j=0
    if len(w)>3 and w[0] in WASL and w[1]==LAM: j=2
    return len(w)>j+1 and w[j] in NM and w[j+1]==SH
if __name__=="__main__":
    for rec in sys.argv[1:]:
        D=data(rec); F=files(D); load_rule(rec); A=[]; B=[]; Nn=[]; Nb=[]
        for k,(u,d,ay) in enumerate(F):
            if not os.path.exists(f"/tmp/rl/lab2/{rec}/{k}.npz"): continue
            h=Heard(rec,k,ay); O=occs(h); stops(h,O); rt=h.rt
            for x,y in zip(O,O[1:]):
                s,a,i=h.W[y.w]
                if a==0 or y.off or y.ph!=x.ph or not D[str(s)]["segs"][a-1]: continue
                e=D[str(s)]; r=(e.get("r") or [None]*999)[a-1]
                if r or not e["w"][a-1]: continue
                o=e["w"][a-1][i]
                if abs(o-y.t)>2: continue
                t=y.t-.2; j=np.searchsorted(rt,y.t-1e-6)-1; tl=float(rt[j]) if j>=0 else y.t
                t2=t
                if nasal((s,a,i)) and y.t-tl>=.35: t2=min(t,tl+.0)
                (Nn if nasal((s,a,i)) else A).append(t-o); (Nb if nasal((s,a,i)) else B).append(t2-o)
        for n,z in (("others",A),("nasal, as written",Nn),("nasal, moved",Nb)):
            z=np.array(z); print(rec,n,len(z),"median",round(float(np.median(z)),3),"within .1/.2/.3/.5",[round(float((abs(z)<v).mean()),3) for v in (.1,.2,.3,.5)],"5/95 %",np.percentile(z,[5,95]).round(2).tolist())
