from com import *
import pickle
O=pickle.load(open('an.pkl','rb'))
def runs(q):
    d=np.diff(np.concatenate([[0],q.astype(int),[0]])); return list(zip(np.nonzero(d==1)[0],np.nonzero(d==-1)[0]))
def headloc(z,w,st,lo=2.5,hi=2.5):
    """the first letter of w near st -> (time, index in hyp, letters missing in front, error share)"""
    best=None
    for n in(8,14,24,40):
        q=w[:n]
        if len(q)<min(n,len(w)): continue
        i0,i1=np.searchsorted(z.hf,[st-lo,st+hi+len(q)*.25]); H=z.hyp[i0:i1]
        if len(H)<2: continue
        r=edlib.align(q,H,mode='HW',task='locations'); er=r['editDistance']/len(q)
        for A,B in r['locations']:
            if A is None or B<A: continue
            f=z.hf[i0+A]
            if f>st+hi: continue
            c=er+.045*abs(f-st-.2)-.006*len(q)
            if best is None or c<best[0]:
                best=(c,f,i0+A,q,H[A:B+1],er)
        if n>=len(w): break
    if not best: return None
    c,f,i,q,h,er=best; p=edlib.align(q,h,mode='NW',task='path')['cigar'] or ''; m=0; k=i
    ops=''.join(c_*int(n_) for n_,c_ in re.findall(r'(\d+)([=XID])',p)); hd=0; j=0
    while j<len(ops)-3 and not(ops[j]=='=' and ops[j+1:j+4].count('=')>=1):      # the first letter heard for certain
        if ops[j] in '=X': k+=1; hd+=1
        elif ops[j]=='I': hd+=1
        else: k+=1
        j+=1
    return (z.hf[k],k,hd,er) if k<len(z.hf) else (f,i,0,er)
def border(z,v,g,f,miss,big=False):
    """the pause between a letter at g and the next thing's first letter at f -> [quiet runs], onset, end of what came before"""
    a=max(0,int((g-.02)*100)); b=int((f+.05)*100); w=v[a:b]
    if len(w)<6: a=max(0,b-30); w=v[a:b]
    lo=np.percentile(v[b:b+300],85); lp=np.percentile(v[max(0,a-300):a+1],85); dip=np.percentile(w,8); thr=min(max(dip+7,lo-32),lo-12); 
    Q=[(p+a,q+a) for p,q in runs(w<thr) if q-p>=4]
    if not Q: k=a+int(w.argmin()); return [(k,k+1)],k,k,dip-lo
    last=[q for q in Q if q[1]-q[0]>=12]; L=max(Q,key=lambda q:q[1]-q[0]) if big or not last else last[-1]; fst=[q for q in Q if q[1]-q[0]>=15]; P=fst[0] if fst else L
    return Q,L[1],P[0],dip-lo,L,P
if __name__=='__main__':
    NEW={}
    for l in('ar','en'):
        for s in range(1,115):
            z=Z(l,s); v=np.maximum(z.bd,z.hi+3); v=np.convolve(v,[.25,.5,.25],'same'); e=D[l][str(s)]
            for a in range(1,len(e['segs'])+1):
                st=e['segs'][a-1][0]; ld=UN['leads'].get(f'{s}:{a}') if l=='ar' else None; w=''.join(map(snorm,ld)) if ld else ''.join(words(s,a))
                h=headloc(z,w,st)
                ok=bool(h) and h[3]<=.34
                if ok: f,i,m=h[:3]
                else:
                    i=int(np.searchsorted(z.hf,st+.05)); i=min(i,len(z.hf)-1); f=z.hf[i]; m=0
                g=z.hf[i-1-min(m,4)] if i>m+1 else max(0,f-3)
                if f-g>4: g=f-4
                b=border(z,v,g,f,m,m>0); q=b[1]/100; p=b[2]/100
                gap=max(0,q-p); run=(b[4][1]-b[4][0])/100 if len(b)>4 else 0
                NEW[l,s,a]=dict(st=st,f=f,g=g,ok=ok,er=h[3] if h else 1,miss=m,on=q,off=p,run=run,dip=b[3],lead=bool(ld),i=i,txt=z.hyp[max(0,i-10):i]+'|'+z.hyp[i:i+10],w=w[:10])
    pickle.dump(NEW,open('new.pkl','wb'))
    for l in('ar','en'):
        R_=[r for k,r in NEW.items() if k[0]==l]; d=np.array([r['on']-r['st'] for r in R_]); print(l,'onset-st',np.percentile(d,[.5,1,2,5,25,50,75,95,98,99,99.5]).round(2)); print('  clipped >=.04s',(d<=-.04).sum(),' <.05 room',(d<.05).sum(),' early >.4',(d>.4).sum(),'pause <.12s',sum(r['run']<.12 for r in R_),'head not found',sum(not r['ok'] for r in R_), 'dip not deep >-15',sum(r['dip']>-15 for r in R_)); u=np.array([r['off']-r['st'] for r in R_]); print('  voice of the one before still on after st',(u>.02).sum())
