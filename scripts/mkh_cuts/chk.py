from cut import *
import sys
O=pickle.load(open('an.pkl','rb')); N=pickle.load(open('new.pkl','rb')); 
for l in('ar','en'):
    n=json.load(open(f'/tmp/mk/mukhtasar_{l}.json')); o=D[l]; A=[];Bd=[];C=[];J=[];lv=[]
    for s in range(1,115):
        z=Z(l,s); v=np.maximum(z.bd,z.hi+3); v=np.convolve(v,[.25,.5,.25],'same'); e=n[str(s)]; p=o[str(s)]; K=len(e['segs']); jj=e.get('j') or {}
        W=z.en
        for a in range(1,K+1):
            st,en=e['segs'][a-1]; r=O[l,s,a]; q=N[l,s,a]
            i=int(st*100); lo=np.percentile(v[i+30:i+330],85); lv.append(v[i-1:i+3].min()-lo)
            # letters between st and the ayah's first letter
            x=z.hyp[slice(*np.searchsorted(z.hf,[st+.03,q['f']-.001]))]
            if q['ok'] and x and q['miss']==0: A.append((s,a,x,q['txt']))
            if q['ok'] and q['f']<st: Bd.append((s,a,st,round(float(q['f']),2),q['txt'],q['w']))
            if l=='ar' and 'L' in r and r['Le']<=.25*r['tn'] and r['L']>en-.02 and (a==K or r['L']<N[l,s,a+1]['f']-.15): C.append((s,a,p['segs'][a-1][1],en,float(r['L'])))
            if a<K and abs(p['segs'][a-1][1]-p['segs'][a][0])<.03:
                h0,h1=int(en*100),int(e['segs'][a][0]*100); w=[1] if h1>h0 and (v[h0:h1]>lo-22).sum()>=6 else []
                if w: C.append(('gap',s,a,en,e['segs'][a][0],int((v[h0:h1]>lo-22).sum()),z.hyp[slice(*np.searchsorted(z.hf,[en-.6,e['segs'][a][0]+.5]))]))
        for a,(f0,t0) in jj.items():
            for nm,t in(('from',f0),('to',t0)):
                i=int(t*100); lo=np.percentile(v[max(0,i-300):i+300],85); J.append((round(v[i-1:i+3].min()-lo),s,int(a),nm,t))
        i=int(e['segs'][-1][1]*100); 
    lv=np.array(lv); print(l,'level at start',np.percentile(lv,[50,90,95,98,99,99.5]).round(),'loud>-20',(lv>-20).sum()); print(' letters before first',len(A),A[:40]); print(' first letter before st',len(Bd),Bd[:60]); print(' tail after end',len(C),C[:40]); print(' jumps loud',[x for x in sorted(J,reverse=True) if x[0]>-22][:40],len(J))
