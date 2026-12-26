from com import *
import glob
for l in('ar','en'):
    T={}
    for f in glob.glob(f'try/{l}-*.json'): T.update(json.load(open(f)))
    n=json.load(open(f'mukhtasar_{l}.json')); o=D[l]; bet=wor=same=0; W=[];Bt=[];Pn=[];Po=[];tail=[]; ex=[]
    for s in range(1,115):
        BK=book(s) if l=='ar' else None
        for a,(hn,ho,ht) in enumerate(T[str(s)],1):
            ld=UN['leads'].get(f'{s}:{a}') if l=='ar' else None; w=''.join(map(snorm,ld)) if ld else ''.join(words(s,a))
            def score(h):
                q=w[:8]; b=min((edlib.align(q,h[:m],mode='NW')['editDistance'],m) for m in range(max(1,len(q)-4),len(q)+6)); return b[0]/len(q)
            def extra(h):
                q=w[:12]; r=edlib.align(q,h,mode='HW',task='locations'); return r['locations'][0][0] if r['editDistance']<=4 and r['locations'] else 0
            x,y=score(hn),score(ho); Pn.append(x);Po.append(y)
            if x<y-.01: bet+=1; Bt.append((y-x,s,a,ho[:14],hn[:14],w[:10]))
            elif x>y+.01: wor+=1; W.append((x-y,s,a,ho[:14],hn[:14],w[:10],round(o[str(s)]['segs'][a-1][0],2),n[str(s)]['segs'][a-1][0]))
            if x>=.5: ex.append((round(x,2),s,a,ho[:14],hn[:14],w[:10]))
    Pn,Po=map(np.array,(Pn,Po)); print(l,'first letters wrong: old mean',Po.mean().round(4),'new',Pn.mean().round(4),'>=.4 old',(Po>=.4).sum(),'new',(Pn>=.4).sum(),'better',bet,'worse',wor)
    print(' worse',*sorted(W,reverse=True)[:35],sep='\n  '); print(' better',*sorted(Bt,reverse=True)[:12],sep='\n  '); print(' bad',len(ex),*sorted(ex,reverse=True)[:45],sep='\n  ')
