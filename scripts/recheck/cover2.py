"""cover2.py rec...: of the ayahs whose first or last words are not heard (cover.py): is there voice enough for them in the piece?"""
import sys;sys.path.insert(0,"/tmp/rl")
from rebreath import *
MUQ={2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}
if __name__=="__main__":
    for rec in sys.argv[1:]:
        N=json.load(open(f"{ND}/new_{rec}.json")); F=files(data(rec)); O=json.load(open(f"/tmp/rl/out/cv_{rec}.json")); Z={}; out=[]
        for x in O:
            if x[3]=="nothing heard":
                if not (x[1]==1 and x[0] in MUQ): out.append(("nothing heard",f"{x[0]}:{x[1]}-{x[2]}",x[4],x[5]))
                continue
            s,p,q,w,Lw,v,Lv,mid,mn,t0,t1,fr,n,k=x
            if p==1 and s in MUQ and Lw and w<=(2 if s==42 else 1): w=Lw=0
            if q<=(2 if s==42 else 1) and s in MUQ: v=Lv=0
            if Lw<4 and Lv<4: continue
            if k not in Z: Z[k]=File(rec,k,F,N)
            X=Z[k]; i0,i1=int(t0*50),int(t1*50); e=X.e[i0:i1]; hi=np.percentile(X.e[max(0,i0-500):i1+500],85); lt=np.sort(np.concatenate([t[(t>=t0-.05)&(t<t1+.2)] for _,t in X.H]))
            if not len(lt): continue
            off=X.wi[(s,p)]; tot=sum(len(X.LT[off+i]) for i in range(n)); loud=e>hi-16
            # the first letter that is matched: the first time a word that is heard begins
            for side,L,ww in (("start",Lw,w),("end",Lv,v)):
                if L<4: continue
                pace=loud.sum()*.02/max(1,tot)
                ws=[X.LT[off+i] for i in (range(ww,min(n,ww+3)) if side=="start" else range(max(0,n-ww-3),n-ww))]; f=np.concatenate(ws) if ws else np.zeros(0,np.uint8); best=None
                from quiet import match
                for h,t in X.H:
                    m=match(h.astype(int),t,[int(c) for c in (f[:6] if side=="start" else f[-6:])],t0-.1,t1+.1,side=="start")
                    if m: best=m[0] if best is None else (min(best,m[0]) if side=="start" else max(best,m[0]))
                if best is None: out.append((side,f"{s}:{p if side=='start' else q}",ww,"words","neighbours not found",round(t0,1),round(t1,1))); continue
                vo=(loud[:max(0,int((best-t0-.1)*50))].sum() if side=="start" else loud[int((best-t0+.1)*50):].sum())*.02; r=vo/max(.05,pace*L)
                if r<.6: out.append((side,f"{s}:{p if side=='start' else q}",ww,"words",L,"letters: voice for them",round(float(vo),2),"s of about",round(float(pace*L),2),"piece",round(t0,1),round(t1,1),"group" if q>p else ""))
        print(rec,len(out),flush=True)
        for x in out[:int(os.environ.get("TOP","12"))]: print("    ",*x)
