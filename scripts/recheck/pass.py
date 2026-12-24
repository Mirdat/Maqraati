"""pass.py rec...: joined groups that hold a whole earlier reading of the same ayahs (he read them one by one, and then all of them in one breath)"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
def lastpass(ev,n):
    """the last place from which all n words are read"""
    for k in range(len(ev)-1,0,-1):
        if ev[k][1]==0 and {i for _,i in ev[k:]}>=set(range(n)): return k
    return 0
if __name__=="__main__":
    T=0
    for rec in sys.argv[1:]:
        N=json.load(open(f"/tmp/rl/new_{rec}.json")); O=[]; tot=0; one=0
        for s,E in N.items():
            if not s.isdigit(): continue
            for j in E.get("jn",[]):
                tot+=1
                if len(j)<3: continue
                n=sum(len(E["w"][a-1]) for a in range(j[0],j[1]+1)); k=lastpass(j[2],n)
                if k: O.append((int(s),j[0],j[1],round(j[2][k][0]-E["segs"][j[0]-1][0],1),round(E["segs"][j[1]-1][1]-j[2][k][0],1)))
            inj={a for j in E.get("jn",[]) for a in range(j[0],j[1]+1)}
            for i,r in enumerate(E.get("r") or []):
                if r and i+1 not in inj and E["w"][i] and lastpass(r,len(E["w"][i])): one+=1
        if O or one: print(rec,"groups",tot,"with a whole earlier reading",len(O),"single ayahs with one",one,O[:12],flush=True)
