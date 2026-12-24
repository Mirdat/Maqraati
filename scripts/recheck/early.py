"""early.py rec... (PAT): by the letters: ayahs at whose beginning the last letters of the ayah before are heard, and ayahs at whose end the first letters of the next one are heard"""
import sys;sys.path.insert(0,"/tmp/rl")
from make import *
PAT=os.environ.get("PAT","/tmp/rl/new_%s.json"); LATE=float(os.environ.get("LATE",".22"))
def lcsn(a,b):
    P=[0]*(len(b)+1)
    for c in a:
        R=[0]
        for i,d in enumerate(b): R.append(max(P[i+1],R[-1],P[i]+(c==d)))
        P=R
    return P[-1]
for rec in sys.argv[1:]:
    N=json.load(open(PAT%rec)); F=files(data(rec)); A=[]; B=[]
    for k,(u,d,ay) in enumerate(F):
        p=f"/tmp/rl/lab2/{rec}/{k}.npz"
        if not os.path.exists(p): continue
        z=np.load(p); H=[]
        for n in "ab":
            t=z[n+"t"]*.02; c=z[n+"k"]; m=RED[c]>0; H.append((t[m],RED[c][m]))
        for s,a in ay:
            E=N[str(s)]
            if a==1 or E.get("fs"): continue
            g=E["segs"][a-1]; w=E["w"][a-1]; pv=E["segs"][a-2]
            if not g or not w or not pv or not -.05<g[0]-pv[1]<.6 or any(j[0]<a<=j[1] for j in E.get("jn",[])): continue
            last=[c_ for q_ in range(len(E["w"][a-2])) for c_ in letters((s,a-1,q_))][-7:]; first=[c_ for q_ in range(min(3,len(w))) for c_ in letters((s,a,q_))][:7]
            x=[]; y=[]
            for t,c in H:
                h=[int(v) for v in c[(t>g[0]+LATE)&(t<g[0]+2.2)]][:9]      # what is heard after the border: how it begins
                best=max(range(0,min(6,len(h))+1),key=lambda i:(lcsn(h[i:i+len(first)],first)-.01*i)) if h else 0
                x.append((lcsn(h[:best],last) if best else 0,best))
                h2=[int(v) for v in c[(t>g[0]-1.6)&(t<g[0]-.02)]][-9:]
                bb=max((i for i in range(1,min(6,len(h2))+1) if h2[-i:]==first[:i]),default=0); y.append(bb if h2[-bb:]!=last[-bb:] else 0)
            if min(v[0] for v in x)>=1 and min(v[1] for v in x)>=1: A.append((f"{s}:{a}",round(g[0],2),x))
            if min(y)>=2: B.append((f"{s}:{a}",round(g[0],2),y))
    print(rec,"tail in the beginning",len(A),[f"{q[0]}@{q[1]}{[v[1] for v in q[2]]}" for q in A][:int(os.environ.get("TOP","14"))],"| beginning in the end",len(B),[f"{q[0]}@{q[1]}{q[2]}" for q in B][:int(os.environ.get("TOP","14"))],flush=True)
