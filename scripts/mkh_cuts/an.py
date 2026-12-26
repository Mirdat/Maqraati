from com import *
import pickle
def loc(q,z,t0,t1,side):
    """place of text q among letters heard in t0..t1 -> (first letter time, last letter time, errors)"""
    i0,i1=np.searchsorted(z.hf,[t0,t1]); H=z.hyp[i0:i1]
    if len(H)<2 or not q: return None
    r=edlib.align(q,H,mode='HW',task='locations'); L=r['locations']; 
    return [(z.hf[i0+a],z.hf[i0+b],r['editDistance'],i0+a,i0+b) for a,b in L if a is not None and b>=a]
OUT={}
for l in('ar','en'):
    for s in range(1,115):
        e=D[l][str(s)]; z=Z(l,s); B=book(s) if l=='ar' else None; n=len(e['segs']); cap=json.load(open(R+f'data/cap/mukhtasar_{l}/{s}.json'))
        for a in range(1,n+1):
            st,en=e['segs'][a-1]; w=''.join(words(s,a)); ld=UN['leads'].get(f'{s}:{a}') if l=='ar' else None
            head=''.join(map(snorm,ld)) if ld else w
            q=head[:14]; C=loc(q,z,st-6,st+7,0); r=dict(st=st,en=en,x=e['x'][a-1],lead=bool(ld),q=q,n=len(q))
            if C: b=min(C,key=lambda c:abs(c[0]-st)); r.update(F=b[0],Fe=b[2],Fi=b[3])
            # last letters of the recitation
            t=w[-14:]; C=loc(t,z,r['x']-7,r['x']+6,1)
            if C: b=min(C,key=lambda c:abs(c[1]-r['x'])); r.update(X=b[1],Xe=b[2],Xi=b[4])
            if l=='ar':
                T=''.join(map(snorm,B.get(a,[]))); t=T[-16:]; C=loc(t,z,en-8,en+5,1)
                if C: b=min(C,key=lambda c:abs(c[1]-en)); r.update(L=b[1],Le=b[2],Li=b[4],tn=len(t))
                h=T[:14]; C=loc(h,z,r['x']-5,r['x']+7,0)
                if C: b=min(C,key=lambda c:abs(c[0]-r['x'])); r.update(P=b[0],Pe=b[2])
            OUT[l,s,a]=r
pickle.dump(OUT,open('an.pkl','wb'))
