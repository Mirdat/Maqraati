from com import *
import glob
for l in('ar','en'):
    T={}
    for f in glob.glob(f'try/{l}-*.json'): T.update(json.load(open(f)))
    n=json.load(open(f'mukhtasar_{l}.json'))
    for s in range(1,115):
        z=Z(l,s); e=n[str(s)]
        for a,(hn,ho,ht) in enumerate(T[str(s)],1):
            ld=UN['leads'].get(f'{s}:{a}') if l=='ar' else None; w=''.join(map(snorm,ld)) if ld else ''.join(words(s,a)); st,en=e['segs'][a-1]
            q=w[:24]
            if len(q)<4: continue
            def at(t0,t1):
                i0,i1=np.searchsorted(z.hf,[t0,t1]); H=z.hyp[i0:i1]
                if len(H)<3: return (99,0,'')
                r=edlib.align(q,H,mode='HW',task='locations'); return (r['editDistance']/len(q),float(z.hf[i0+(r['locations'][0][0] or 0)]),H[r['locations'][0][0] or 0:][:24])
            # as heard right at the start
            i=np.searchsorted(z.hf,st+.02); H=z.hyp[i:i+34]; r=min(edlib.align(q,H[k:k+len(q)+4],mode='SHW')['editDistance'] for k in range(4))/len(q)
            if r<=.3: continue
            b=at(st-25,st+1.0); c=at(st-1,min(en,st+25))
            m=min(b,c)
            if m[0]<r-.12 and abs(m[1]-st)>.5: print(l,s,a,'st',st,'here',round(r,2),H[:22],'| best',round(m[0],2),'at',round(m[1],2),m[2],'<-',q,'x',e['x'][a-1],'prev x',e['x'][a-2] if a>1 else '')
            elif r>.45: print('   ?',l,s,a,st,round(r,2),H[:24],'<-',q,'best',round(m[0],2),round(m[1],2))
