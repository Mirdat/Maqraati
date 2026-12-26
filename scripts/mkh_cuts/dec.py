from cut import *
N=pickle.load(open('new.pkl','rb')); F={}; L1=[];L2=[];cnt={}
def ctx(z,a,b,marks):
    t='';p=None
    for i in range(*np.searchsorted(z.hf,[a,b])):
        f=z.hf[i]
        for c,m in marks:
            if (p is None or p<m) and m<=f: t+=c
        if p is not None and f-p>.35: t+='_'
        t+=z.hyp[i]; p=f
    return t
for l in('ar','en'):
    for s in range(1,115):
        z=Z(l,s); v=np.maximum(z.bd,z.hi+3); v=np.convolve(v,[.25,.5,.25],'same'); z.v=v; e=D[l][str(s)]
        for a in range(1,len(e['segs'])+1):
            r=N[l,s,a]; S=r['st']; i=int(S*100); lo=np.percentile(v[i+20:i+320],85); w0=max(0,i-150); w=v[w0:i+60]; dip=np.percentile(w,8); thr=min(max(dip+7,lo-32),lo-12)
            Q=[(p+w0,q+w0) for p,q in runs(w<thr) if q-p>=12]
            C=[q for q in Q if q[0]<=i+20 and q[1]>=i-25]
            k=(l,s,a)
            if C:
                q=max(C,key=lambda q:q[1]-q[0]); q0=q
                while 1:      # a click or a breath in the pause: the last quiet stretch before the voice
                    nx=[p for p in Q if q[1]<p[0]<=q[1]+35 and p[1]/100<=r['f']+.06 and not ((z.hf>q[1]/100+.02)&(z.hf<p[1]/100-.0)).any()]
                    if not nx: break
                    q=nx[-1]
                on=q[1]/100
                # letters heard for certain before this pause, or the ayah's letters after a later one
                strong=r['ok'] and r['er']<=.2 and r['miss']==0
                if strong and (r['f']<q0[0]/100-.02): how='conflict-early'
                elif strong and r['f']-on>.45: how='conflict-late'
                else: how='run'
                F[k]=dict(on=on,off=q0[0]/100,how=how,q0=q[0]/100)
            else: F[k]=dict(on=r['on'],off=r['off'],how='letters')
            cnt[l,F[k]['how']]=cnt.get((l,F[k]['how']),0)+1
            d=F[k]['on']-S-.16
            if F[k]['how']!='run' or abs(d)>.25:
                L1.append((k,F[k]['how'],round(S,2),round(F[k]['on'],2),round(r['on'],2),round(float(r['f']),2),[(p/100,q/100) for p,q in Q],ctx(z,S-1.3,S+2.2,[('^',S),('|',F[k]['on']+.04)]),r['w'],round(r['run'],2),round(r['dip'])))
pickle.dump(F,open('dec.pkl','wb')); print(cnt)
for x in L1:
    if x[1]!='letters' or abs(x[3]-x[2]-.16)>.2: print(*x)
