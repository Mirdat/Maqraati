import sys;sys.path.insert(0,"/tmp/rl")
from make import *
import difflib
def runs(D,N,seen):
    """ayahs where the present data repeats words that the new one does not: (surah, ayah, words, times)"""
    out=[]
    for s,e in N.items():
        if not s.isdigit(): continue
        inj={a for g in e.get("jn",[]) for a in range(g[0],g[1]+1)}
        for i,g in enumerate(e["segs"]):
            a=i+1
            if not g or not D[s]["segs"][i] or a in inj or (int(s),a) not in seen: continue
            x,y=evs(D[s],a),evs(e,a); sx,sy=[w for _,w in x],[w for _,w in y]
            if sx==sy: continue
            extra=[]
            for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,sx,sy,autojunk=False).get_opcodes():
                if tag in("delete","replace") and i2-i1>0: extra+=x[i1:i2]
            more=[]
            for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,sx,sy,autojunk=False).get_opcodes():
                if tag in("insert","replace") and j2-j1>0: more+=y[j1:j2]
            out.append((int(s),a,extra,more))
    return out
if __name__=="__main__":
    for rec in sys.argv[1:]:
        D=data(rec); N=json.load(open(f"/tmp/rl/new_{rec}.json")); F=files(D); R=runs(D,N,{q for _,_,ay in F for q in ay}); print(rec,"ayahs",len(R),"only more words",sum(1 for r in R if not r[2]),"only fewer",sum(1 for r in R if not r[3]),"both",sum(1 for r in R if r[2] and r[3]))
        for s,a,x,m in [r for r in R if r[2]][:16]: print("  ",s,a,"was",[(w,t) for t,w in x][:7],"now",[(w,t) for t,w in m][:7])
