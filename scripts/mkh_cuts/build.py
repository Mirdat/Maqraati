from cut import *
import copy
F=pickle.load(open('dec.pkl','rb')); N=pickle.load(open('new.pkl','rb'))
HAND={('ar',19,91):2295.33,('ar',20,28):453.58,('ar',79,38):397.05,('ar',14,50):2195.70,('en',9,112):6317.21,('en',33,2):91.28,('en',67,12):359.57,('en',77,19):180.36,('en',79,17):191.12,('en',79,40):450.05,('en',88,10):135.38,('en',73,12):200.43,('en',92,4):72.51,('en',107,6):96.6,('en',2,219):12111.04,('en',68,5):120.95,('en',10,1):None,('en',11,1):None,('en',15,1):None,('en',68,1):None}
rep={}; RV={(r[0],r[1],r[2]) for r in json.load(open('revert.json')) if r[8]=='REVERT'}; HAND[('ar',30,50)]=1923.5; nrv=0
for l in('ar','en'):
    o=D[l]; n=copy.deepcopy(o); ch=0; mv=[]
    for s in range(1,115):
        e=o[str(s)]; g=n[str(s)]; z=Z(l,s); v=np.maximum(z.bd,z.hi+3); v=np.convolve(v,[.25,.5,.25],'same'); K=len(e['segs']); NS=[];OF=[]
        for a in range(1,K+1):
            k=(l,s,a); f=F[k]; r=N[k]; S=e['segs'][a-1][0]; on=f['on']; off=f['off']; hand=k in HAND
            if hand: on=HAND[k] if HAND[k] is not None else on
            if r['ok'] and r['er']<=.2 and r['miss']==0 and not f['how'].startswith('conflict') and not hand and 0<=on-(r['f']-.10)<.2: on=round(float(r['f'])-.10,2)
            if hand or f['how']=='letters':      # what quiet there is just before
                i=int(on*100); lo=np.percentile(v[i+20:i+320],85); j=i
                w0=v[max(0,i-60):i+1]; thr=min(max(w0.min()+5,lo-28),lo-12)
                while j>0 and i-j<150 and (v[j-1]<thr): j-=1
                off=j/100
            room=max(0,on-max(off,f.get('q0',off) if not hand else off)); lead=min(.25,room*.5) if room>=.06 else .02
            NS.append(round(on-lead,2)); OF.append(min(off,on-lead))
            if k in RV and room<.2: NS[-1]=float(S); OF[-1]=float(S); on=S+.02; nrv+=1      # joined to what came before: heard cleaner from the old place
            rep[k]=dict(on=on,off=off,room=round(room,2))
        for i in range(K):
            S,En=e['segs'][i]; g['segs'][i][0]=float(NS[i])
            if i and abs(e['segs'][i-1][1]-S)<.03:
                t=min(NS[i],round(OF[i]+min(.45,max(.0,NS[i]-OF[i])),2)); t=max(t,round(OF[i],2)); h0,h1=int(t*100),int(NS[i]*100); lo_=np.percentile(v[h1+30:h1+330],85); t=NS[i] if h1>h0 and (v[h0:h1]>lo_-24).sum()>=5 else t; g['segs'][i-1][1]=float(t)
            d=NS[i]-S; on=rep[l,s,i+1]['on']; w=g['w'][i]; old=e['w'][i]
            if w:
                t0=round(max(NS[i]+.02,on-.02),2)
                if abs(t0-w[0])>.08 or w[0]<NS[i]:
                    w[0]=float(t0)
                    for q in range(1,len(w)):
                        if w[q]<w[q-1]+.06: w[q]=round(w[q-1]+.12,2)
                    R_=g.get('r') and g['r'][i]
                    if R_:
                        for x in R_:
                            if x[1]==0: x[0]=float(t0); break
                        R_.sort(key=lambda x:x[0])
            if abs(d)>.12: ch+=1
        J=g.get('j') or {}
        for a,(f0,t0) in list(J.items()):
            a=int(a)
            if a<K and abs(f0-e['segs'][a][0])<.6 and a in range(1,K):      # it leaves where the next ayah begins
                J[str(a)][0]=float(max(round(OF[a]+min(.45,max(0,NS[a]-OF[a])),2),round(OF[a],2)))
            i=int(t0*100); lo=np.percentile(v[i+20:i+320],85); 
            if l=='ar' and v[i-1:i+3].min()>lo-22:
                k=max(0,i-60)+int(v[max(0,i-60):i+25].argmin()); print('jump to',l,s,a,t0,'->',k/100,round(v[i-1:i+3].min()-lo),round(v[k]-lo)); J[str(a)][1]=k/100 if v[k]<v[i-1:i+3].min()-5 else t0
        for i in range(K):
            if g['segs'][i][1]<=g['segs'][i][0]+.5: print('SHORT',l,s,i+1,g['segs'][i],e['segs'][i])
            if g['w'][i] and any(b<=a for a,b in zip(g['w'][i],g['w'][i][1:])) and not any(b<=a for a,b in zip(e['w'][i],e['w'][i][1:])): print('ORDER',l,s,i+1)
            if g['x'][i]<g['w'][i][-1]: print('X<w',l,s,i+1,g['x'][i],g['w'][i][-2:],e['w'][i][-2:])
    if l=='ar':
        g=n['30']; g['w'][49]=[1923.5,1925.0,1928.4,1929.5,1930.7]+o['30']['w'][49][5:]
        g['r']=g.get('r') or [None]*len(g['segs']); g['r'][49]=[[t,i] for i,t in enumerate(g['w'][49][:5])]+[[t,i] for i,t in enumerate(o['30']['w'][49])]
        print('30:49-50',g['segs'][48:50],g['r'][49][:9]); print('kept at the old place',nrv)
    pickle.dump(rep,open('rep.pkl','wb')); json.dump(n,open(f'/tmp/mk/mukhtasar_{l}.json','w'),ensure_ascii=False,separators=(',',':'))
    d=np.array([n[s]['segs'][i][0]-o[s]['segs'][i][0] for s in o for i in range(len(o[s]['segs']))]); q=np.array([n[s]['segs'][i][1]-o[s]['segs'][i][1] for s in o for i in range(len(o[s]['segs']))])
    room=np.array([r['room'] for k,r in rep.items() if k[0]==l]); print(l,'start moved',np.percentile(d,[1,5,25,50,75,95,99]).round(2),'>.12:',ch,'end moved',np.percentile(q,[1,5,25,50,75,95,99]).round(2),'room pct',np.percentile(room,[1,2,5,25,50]),'no pause at all',(room<.06).sum(),'j',sum(len(e.get('j') or {}) for e in o.values()))
    print('  seams not adjoining',sum(abs(o[s]['segs'][i-1][1]-o[s]['segs'][i][0])>=.03 for s in o for i in range(1,len(o[s]['segs']))))
