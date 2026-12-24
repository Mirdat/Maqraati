"""with the known word times of the single-ayah files (same reading): is a beginning or an end cut off? cutcheck.py rec..."""
import sys,json,os;sys.path.insert(0,"/tmp/rl")
import numpy as np
from make import EA_ID, WORDS
R0="/home/claude/maqraati/"
for rec in sys.argv[1:]:
    p=R0+f"data/w/ea_{EA_ID[rec]}.json"
    if rec not in EA_ID or not os.path.exists(p): print(rec,"no known times"); continue
    EA=json.load(open(p)); N=json.load(open(os.environ.get("PAT","/tmp/rl/new_%s.json")%rec)); n=0; B=[]; E=[]; G=[]
    for s in range(1,115):
        e=N.get(str(s)); x=EA.get(str(s))
        if not e or not x: continue
        for a in range(1,len(WORDS[s-1])+1):
            g=e["segs"][a-1]; w=e["w"][a-1]; r=(e.get("r") or [None]*400)[a-1]; o=x[a-1] if a<=len(x) else None
            if not g or not o or not w: continue
            first={}
            for t,i in (o if isinstance(o[0],list) else [[t,i] for i,t in enumerate(o)]):
                if i>=0 and i not in first: first[i]=t
            last=max(o,key=lambda z:z[0])[0] if isinstance(o[0],list) else o[-1]
            new={}
            for t,i in (r or [[t,i] for i,t in enumerate(w)]):
                if i>=0 and i not in new: new[i]=t
            k=[i for i in first if i in new]
            if len(k)<3: continue
            d=np.array([new[i]-first[i] for i in k]); b=float(np.median(d))
            if np.percentile(np.abs(d-b),60)>.2: continue
            n+=1; t0=first[min(first)]+b; t1=last+b
            if g[0]>t0+.12: B.append((round(g[0]-t0,2),s,a))
            if g[1]<t1+.15: E.append((round(t1-g[1],2),s,a))
    B.sort(reverse=True); E.sort(reverse=True)
    print(rec,"compared",n,"| beginnings cut:",len(B),B[:14],"| ends cut:",len(E),E[:14],flush=True)
